# Semantik Arama Motoru

![Testler](https://github.com/sametkapan/semantik-arama-motoru/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-009688)
![ChromaDB](https://img.shields.io/badge/ChromaDB-vekt%C3%B6r%20DB-orange)

**Kelimelere değil, anlama göre arama yapan** bir belge arama motoru. Belgelerinizi (TXT, Markdown, PDF, Word) yüklersiniz; motor bunları parçalara ayırır, her parçayı çok dilli bir yapay zekâ modeliyle **vektöre (embedding)** dönüştürür ve **ChromaDB** vektör veritabanında saklar. Arama yaptığınızda sorgunuz da vektöre çevrilir ve **anlamca en yakın** paragraflar benzerlik skorlarıyla listelenir.

> Örnek: *"araba neden pahalandı"* araması, içinde "araba" kelimesi hiç geçmeyen *"Otomobil fiyatları döviz kuru nedeniyle yükseldi"* paragrafını bulur.

<!-- Ekran görüntüsü: uygulamayı çalıştırıp docs/ekran-goruntusu.png olarak kaydedin ve aşağıdaki satırın yorumunu kaldırın -->
<!-- ![Uygulama ekranı](docs/ekran-goruntusu.png) -->

## Özellikler

- 📄 **Belge yükleme:** TXT, MD, PDF (sayfa numarasıyla) ve DOCX (tablolar dahil)
- ✂️ **Akıllı parçalama:** Cümle sınırlarına saygılı, örtüşmeli (overlapping) chunking
- 🧠 **Çok dilli embedding:** `intfloat/multilingual-e5-small` (384 boyut, Türkçe destekli, diller arası arama)
- 🔎 **Anlamsal arama:** Kosinüs benzerliği + HNSW indeksi, belge bazında filtreleme
- 🎯 **İlgililik filtresi:** Mutlak (`min_score`) + göreli (`relative_margin`) eşik; alakasız sonuçları gizler, cevabı olmayan sorularda "ilgili sonuç bulunamadı" der
- 📊 **Değerlendirme:** 20 sorguluk etiketli set ile Hit@1, Hit@3, MRR, filtre başarımı ve p50/p95 yanıt süresi
- 🗂️ **Belge yönetimi:** Listeleme, silme, aynı belgenin tekrar yüklenmesini engelleme (SHA-256)
- 💾 **Kalıcı veri:** ChromaDB (vektörler) + SQLite (belge kayıtları), yeniden başlatınca veriler kaybolmaz
- 🌐 **Web arayüzü + REST API:** Sürükle-bırak yükleme, Swagger dokümantasyonu (`/docs`)
- ⚠️ **Hata yönetimi:** Desteklenmeyen tür (415), çok büyük dosya (413), boş belge (422), tekrar yükleme (409), bulunamadı (404)
- ✅ **Otomatik testler:** Birim, entegrasyon ve API testleri + GitHub Actions CI

## Nasıl çalışır?

```mermaid
flowchart LR
    subgraph Yükleme
        A[Belge] --> B[Metin çıkarma] --> C[Parçalama] --> D[Embedding<br/>passage: ...]
        D --> E[(ChromaDB<br/>vektörler)]
        B --> F[(SQLite<br/>belge kayıtları)]
    end
    subgraph Arama
        Q[Sorgu] --> R[Embedding<br/>query: ...] --> S{HNSW<br/>en yakın k}
        E --> S --> T[Sonuçlar + skor]
    end
```

## Mimari

Katmanlı mimari kullanılmıştır; her katman yalnızca bir alttakini tanır:

| Katman | Dosya | Sorumluluk |
|---|---|---|
| Sunum | `static/` | Web arayüzü (HTML/CSS/JS) |
| API | `app/main.py`, `app/schemas.py` | HTTP uç noktaları, doğrulama, hata → JSON |
| Servis | `app/services/search_service.py` | İş kuralları, yükleme ve arama akışı |
| Bileşenler | `extractor.py`, `chunker.py`, `embedder.py` | Metin çıkarma, parçalama, vektörleştirme |
| Veri | `vector_store.py`, `document_repository.py` | ChromaDB ve SQLite erişimi |

## Kurulum

**Gereksinim:** Python 3.10 – 3.12 (önerilen 3.12), internet bağlantısı (ilk çalıştırmada model ~470 MB indirilir).

```powershell
git clone https://github.com/sametkapan/semantik-arama-motoru.git
cd semantik-arama-motoru

python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate

pip install -r requirements-dev.txt
```

> **Windows notu:** `activate` komutu *"running scripts is disabled on this system"* hatası verirse PowerShell'in betik politikasını yalnızca kendi kullanıcınız için bir kez değiştirin, ardından tekrar etkinleştirin:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
> ```

## Çalıştırma

```powershell
python -m uvicorn app.main:app --reload
```

- Arayüz: <http://127.0.0.1:8000>
- API dokümantasyonu (Swagger): <http://127.0.0.1:8000/docs>

`sample_docs/` klasöründeki örnek belgeleri arayüze sürükleyerek hemen deneyebilirsiniz.

### Ayarlar (isteğe bağlı ortam değişkenleri)

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `EMBEDDING_MODEL` | `intfloat/multilingual-e5-small` | Hugging Face model adı |
| `DATA_DIR` | `./data` | Veritabanı klasörü |
| `CHUNK_SIZE` | `600` | Parça boyutu (karakter) |
| `CHUNK_OVERLAP` | `100` | Parçalar arası örtüşme (karakter) |
| `MAX_FILE_MB` | `10` | En büyük dosya boyutu |
| `MIN_SCORE` | `0.82` | İlgililik filtresi: mutlak eşik (değerlendirme setiyle seçildi) |
| `RELATIVE_MARGIN` | `0.05` | İlgililik filtresi: en iyi skora göre göreli eşik |

## API

| Yöntem | Uç nokta | Açıklama |
|---|---|---|
| `GET` | `/api/health` | Durum, belge/parça sayısı, model bilgisi |
| `POST` | `/api/documents` | Belge yükle (multipart `file`) |
| `GET` | `/api/documents` | Belgeleri listele |
| `GET` | `/api/documents/{id}` | Belge ayrıntısı |
| `DELETE` | `/api/documents/{id}` | Belgeyi ve tüm parçalarını sil |
| `POST` | `/api/search` | Anlamsal arama |

```bash
curl -X POST http://127.0.0.1:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query": "araba neden pahalandı", "top_k": 3, "only_relevant": true}'
```

`only_relevant: false` gönderilirse ilgililik filtresi uygulanmaz ve en yakın `top_k` sonuç olduğu gibi döner. Yanıttaki `filtered_out` alanı filtrenin kaç sonucu gizlediğini gösterir.

## Testler

```powershell
pytest               # hızlı testler (sahte embedder, internet gerekmez)
pytest -m model      # gerçek modelle anlamsal arama testleri
```

Hızlı testlerde gerçek model yerine deterministik bir `HashingEmbedder` kullanılır (Dependency Injection). Böylece testler saniyeler içinde ve internetsiz çalışır. `-m model` testleri ise kelime ortaklığı olmayan sorguların (ör. "araba" → "otomobil", İngilizce sorgu → Türkçe belge) doğru belgeyi bulduğunu gerçek modelle doğrular.

## Değerlendirme

```powershell
python scripts/evaluate.py           # gerçek modelle (sonuç: eval/sonuclar.md)
python scripts/evaluate.py --temel   # karşılaştırma: kelime sayımına dayalı temel yöntem
```

`eval/sorgular.json` içindeki 20 sorgu (16 cevaplı, 4 cevapsız) elle etiketlenmiştir. Betik; Hit@1, Hit@3, MRR, ilgililik filtresinin duyarlılık/reddetme/kesinlik oranlarını ve p50/p95 yanıt süresini hesaplar, ayrıca eşik değerlerini bir ızgara üzerinde tarayarak en iyi kombinasyonları listeler.

Örnek belgelerin bir kısmı Türkçe Vikipedi'den alınmıştır (CC BY-SA 4.0); ayrıntılar `sample_docs/vikipedi/KAYNAKLAR.md` dosyasındadır.

## Proje yapısı

```
semantik-arama-motoru/
├── app/
│   ├── main.py                  # FastAPI uygulaması ve uç noktalar
│   ├── schemas.py               # Pydantic istek/yanıt modelleri
│   ├── config.py                # Ayarlar
│   ├── exceptions.py            # Uygulamaya özel hatalar
│   └── services/
│       ├── search_service.py    # İş mantığı
│       ├── extractor.py         # TXT/MD/PDF/DOCX metin çıkarma
│       ├── chunker.py           # Örtüşmeli parçalama algoritması
│       ├── embedder.py          # Sentence-Transformers sarmalayıcısı
│       ├── vector_store.py      # ChromaDB katmanı
│       ├── relevance.py         # İlgililik filtresi (mutlak + göreli eşik)
│       └── document_repository.py  # SQLite katmanı
├── static/                      # Web arayüzü
├── tests/                       # pytest testleri
├── sample_docs/                 # Demo belgeleri (vikipedi/ alt klasörü CC BY-SA)
├── eval/sorgular.json           # 20 sorguluk değerlendirme seti
├── scripts/evaluate.py          # Değerlendirme betiği
└── .github/workflows/tests.yml  # CI
```

## Teknolojiler

Python · FastAPI · ChromaDB · Sentence-Transformers · SQLite · pypdf · python-docx · pytest · GitHub Actions

## Geliştirici

**Samet Kapan** — Kastamonu Üniversitesi Bilgisayar Mühendisliği
Yazılım Mühendisliği dersi final projesi (2026)
