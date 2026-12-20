"""İlgililik filtresi: alakasız sonuçları elemek.

SORUN
Vektör araması bir k-en yakın komşu (kNN) aramasıdır: "alakalı mı?" diye sormaz,
yalnızca "en yakın k parça hangileri?" diye sorar. İlgili yalnızca 2 parça olsa
bile top_k=5 istenirse 5 sonuç döner. Ayrıca e5 modeli kosinüs skorlarını
genellikle 0,7–1,0 aralığına sıkıştırır; bu yüzden alakasız parçalar da
"yüksek görünen" skorlar (ör. 0,77) alır.

ÇÖZÜM: İki kuralın birlikte uygulanması
  A) Mutlak eşik   : skoru min_score'un altında kalan sonuç gösterilmez.
                     → Hiçbir şeyle ilgisi olmayan sorularda "sonuç yok" denebilir.
  B) Göreli eşik   : en iyi skordan relative_margin'den fazla düşük kalan sonuç
                     gösterilmez. → Her sorguda kendini ayarlar; ilgili sonuçlarla
                     ilgisizler arasındaki skor "kırılmasını" yakalar.

Örnek (min_score=0.80, relative_margin=0.05 — anlatım için):
  skorlar 0.846, 0.839, 0.773, 0.771, 0.768
  B kuralı: 0.846 - 0.05 = 0.796 → 0.773 ve altı elenir
  A kuralı: 0.80 altı elenir
  sonuç  : 0.846, 0.839
"""

from app.services.vector_store import ChunkHit


def filter_relevant(hits: list[ChunkHit], min_score: float, relative_margin: float) -> list[ChunkHit]:
    """Skora göre azalan sırada gelen sonuçlardan ilgili olanları döndürür."""
    if not hits:
        return []
    best = max(h.score for h in hits)
    cutoff = max(min_score, best - relative_margin)
    return [h for h in hits if h.score >= cutoff]
