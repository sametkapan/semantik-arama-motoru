"""Arama kalitesi ve performans değerlendirmesi.

Kullanım (proje kök klasöründen):
    python scripts/evaluate.py           # gerçek embedding modeliyle
    python scripts/evaluate.py --temel   # karşılaştırma: kelime sayımına dayalı temel yöntem

Ne yapar?
1. Geçici bir veritabanı oluşturup eval/sorgular.json içindeki belgeleri yükler.
2. 20 sorguyu GERÇEK modelle çalıştırır ve şu metrikleri hesaplar:
   - Hit@1  : Doğru belge ilk sırada mı?
   - Hit@3  : Doğru belge ilk 3 sonuçta mı?
   - MRR    : Doğru belgenin sırasının tersi (1. sıra=1, 2. sıra=0,5 ...) ortalaması
   - İlgililik filtresi (mevcut ayarlarla):
       * Cevabı olan sorularda doğru belgenin filtreden geçme oranı (duyarlılık)
       * Cevabı olmayan sorularda "ilgili sonuç yok" deme oranı (reddetme)
       * Gösterilen sonuçların doğru belgeye ait olma oranı (kesinlik)
   - Yanıt süresi: her sorgu 5 kez çalıştırılır; p50 ve p95 (ms)
3. Eşik değerlerini (min_score, relative_margin) bir ızgara üzerinde dener ve
   en iyi kombinasyonları listeler. Böylece eşik "tahminle" değil ölçümle seçilir.
4. Sonuçları eval/sonuclar.md dosyasına yazar.
"""

import json
import statistics
import sys
import tempfile
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import load_settings  # noqa: E402
from app.services.document_repository import DocumentRepository  # noqa: E402
from app.services.embedder import SentenceTransformerEmbedder  # noqa: E402
from app.services.relevance import filter_relevant  # noqa: E402
from app.services.search_service import SearchService  # noqa: E402
from app.services.vector_store import VectorStore  # noqa: E402

TOP_K = 5
REPEAT = 5


def percentile(values, p):
    ordered = sorted(values)
    index = round((p / 100) * (len(ordered) - 1))
    return ordered[index]


def rank_of(expected, hits):
    """Doğru belgenin ilk göründüğü sıra (1'den başlar); yoksa None."""
    for i, hit in enumerate(hits, start=1):
        if hit.filename == expected:
            return i
    return None


def filter_metrics(runs, min_score, margin):
    """Verilen eşiklerle filtre davranışını ölçer (yeniden sorgu yapmadan)."""
    kept, rejected, shown, correct_shown = 0, 0, 0, 0
    answerable = [r for r in runs if r["beklenen"]]
    unanswerable = [r for r in runs if not r["beklenen"]]
    for r in answerable:
        result = filter_relevant(r["hits"], min_score, margin)
        kept += any(h.filename == r["beklenen"] for h in result)
        shown += len(result)
        correct_shown += sum(h.filename == r["beklenen"] for h in result)
    for r in unanswerable:
        rejected += not filter_relevant(r["hits"], min_score, margin)
    recall = kept / len(answerable) if answerable else 0
    rejection = rejected / len(unanswerable) if unanswerable else 0
    precision = correct_shown / shown if shown else 0
    return {"duyarlilik": recall, "reddetme": rejection, "kesinlik": precision,
            "denge": (recall + rejection) / 2}


def main():
    baseline = "--temel" in sys.argv
    data = json.loads((ROOT / "eval" / "sorgular.json").read_text(encoding="utf-8"))
    base = load_settings()

    # ignore_cleanup_errors: Windows'ta ChromaDB dosyaları açık kalabildiği için silme hatası yok sayılır
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        settings = replace(base, data_dir=Path(tmp))
        if baseline:
            # Kelimeleri sayıp vektöre çeviren, anlamı bilmeyen yöntem (anahtar kelime araması benzeri)
            from tests.conftest import HashingEmbedder

            embedder = HashingEmbedder()
        else:
            print(f"Model yükleniyor: {settings.model_name}")
            embedder = SentenceTransformerEmbedder(settings.model_name)
        service = SearchService(
            settings=settings,
            embedder=embedder,
            vector_store=VectorStore(settings.data_dir / "chroma", settings.collection_name),
            repository=DocumentRepository(settings.data_dir / "documents.db"),
        )

        ingest_times = []
        for rel in data["belgeler"]:
            path = ROOT / rel
            start = time.perf_counter()
            record = service.ingest(path.name, path.read_bytes())
            ingest_times.append((time.perf_counter() - start) * 1000)
            print(f"  yüklendi: {path.name:28s} {record.chunk_count:3d} parça")
        total_chunks = service.vector_store.count()

        # Isınma: ilk çağrı modelin hazırlanması nedeniyle yavaştır, ölçüme katılmaz
        service.search("ısınma sorgusu", only_relevant=False)

        runs, latencies = [], []
        for q in data["sorgular"]:
            response = service.search(q["sorgu"], top_k=TOP_K, only_relevant=False)
            for _ in range(REPEAT):
                latencies.append(service.search(q["sorgu"], top_k=TOP_K, only_relevant=False).took_ms)
            runs.append({**q, "hits": response.results})

        # VectorStore'un Windows'ta dosya kilidini bırakması için referansları temizle
        del service

    answerable = [r for r in runs if r["beklenen"]]
    ranks = [rank_of(r["beklenen"], r["hits"]) for r in answerable]
    hit1 = sum(1 for k in ranks if k == 1) / len(ranks)
    hit3 = sum(1 for k in ranks if k and k <= 3) / len(ranks)
    mrr = sum(1 / k for k in ranks if k) / len(ranks)
    current = filter_metrics(runs, base.min_score, base.relative_margin)

    grid = []
    for ms in [x / 100 for x in range(74, 89)]:
        for mg in [x / 100 for x in range(1, 11)]:
            grid.append((ms, mg, filter_metrics(runs, ms, mg)))
    grid.sort(key=lambda g: (g[2]["denge"], g[2]["kesinlik"], g[0]), reverse=True)

    # ------------------------------------------------------------ rapor
    lines = []
    out = lines.append
    out("# Değerlendirme Sonuçları\n")
    out(f"- Yöntem: `{'temel: kelime sayımı (bag-of-words)' if baseline else base.model_name}`")
    out(f"- Belge sayısı: {len(data['belgeler'])}, parça sayısı: {total_chunks}")
    out(f"- Sorgu sayısı: {len(runs)} ({len(answerable)} cevaplı, {len(runs) - len(answerable)} cevapsız)")
    out(f"- Belge yükleme süresi (ortalama): {statistics.mean(ingest_times):.0f} ms\n")
    out("## Sıralama kalitesi (filtre kapalı, top_k=5)\n")
    out("| Metrik | Değer |\n|---|---|")
    out(f"| Hit@1 | {hit1:.0%} |")
    out(f"| Hit@3 | {hit3:.0%} |")
    out(f"| MRR | {mrr:.3f} |\n")
    out(f"## İlgililik filtresi (min_score={base.min_score}, relative_margin={base.relative_margin})\n")
    out("| Metrik | Değer |\n|---|---|")
    out(f"| Duyarlılık (cevaplı sorularda doğru belge gösterildi) | {current['duyarlilik']:.0%} |")
    out(f"| Reddetme (cevapsız sorularda 'sonuç yok' dendi) | {current['reddetme']:.0%} |")
    out(f"| Kesinlik (gösterilen sonuçların doğru belgeden olması) | {current['kesinlik']:.0%} |\n")
    out(f"## Yanıt süresi ({len(latencies)} ölçüm)\n")
    out("| p50 | p95 | en yüksek |\n|---|---|---|")
    out(f"| {percentile(latencies, 50):.1f} ms | {percentile(latencies, 95):.1f} ms | {max(latencies):.1f} ms |\n")
    out("## Eşik taraması (en iyi 8 kombinasyon)\n")
    out("| min_score | relative_margin | Duyarlılık | Reddetme | Kesinlik |\n|---|---|---|---|---|")
    for ms, mg, m in grid[:8]:
        out(f"| {ms:.2f} | {mg:.2f} | {m['duyarlilik']:.0%} | {m['reddetme']:.0%} | {m['kesinlik']:.0%} |")
    out("\n## Sorgu bazında sonuçlar\n")
    out("| Kimlik | Sorgu | Beklenen | 1. sonuç (skor) | Sıra | Filtre sonrası |\n|---|---|---|---|---|---|")
    for r in runs:
        top = r["hits"][0]
        rank = rank_of(r["beklenen"], r["hits"]) if r["beklenen"] else "–"
        shown = filter_relevant(r["hits"], base.min_score, base.relative_margin)
        after = f"{len(shown)} sonuç" if shown else "sonuç yok"
        out(f"| {r['id']} | {r['sorgu']} | {r['beklenen'] or '(cevapsız)'} | "
            f"{top.filename} ({top.score:.3f}) | {rank or 'ilk 5 dışı'} | {after} |")

    report = "\n".join(lines)
    out_file = ROOT / "eval" / ("sonuclar_temel.md" if baseline else "sonuclar.md")
    out_file.write_text(report + "\n", encoding="utf-8")
    print()
    print(report)
    print(f"\nRapor kaydedildi: {out_file}")


if __name__ == "__main__":
    main()
