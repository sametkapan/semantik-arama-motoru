"""Uygulama ayarları.

Tüm ayarlar ortam değişkenleriyle (environment variables) değiştirilebilir.
Böylece kodu değiştirmeden farklı model, farklı veritabanı yolu vb. denenebilir.
"""

import os
from dataclasses import dataclass
from pathlib import Path

# Proje kök klasörü (app/ klasörünün bir üstü)
BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    # Embedding modeli: Türkçe dahil 100'den fazla dili destekleyen küçük ve hızlı bir model.
    model_name: str = "intfloat/multilingual-e5-small"
    # Verilerin diske kaydedileceği klasör (ChromaDB + SQLite)
    data_dir: Path = BASE_DIR / "data"
    # ChromaDB koleksiyon adı
    collection_name: str = "belgeler"
    # Parçalama (chunking) ayarları — karakter cinsinden
    chunk_size: int = 600
    chunk_overlap: int = 100
    # Yüklenebilecek en büyük dosya boyutu (MB)
    max_file_mb: int = 10
    # Varsayılan ve en fazla döndürülecek sonuç sayısı
    default_top_k: int = 5
    max_top_k: int = 20
    # Sorgu metni için üst sınır (karakter)
    max_query_chars: int = 500
    # İlgililik filtresi (bkz. app/services/relevance.py)
    # Değerler scripts/evaluate.py ile 20 sorguluk etiketli sette 150 kombinasyon
    # denenerek seçildi: min_score=0.82 tüm en iyi sonuçlarda ortak; relative_margin
    # 0.03–0.10 aralığında sonuç değişmiyor, bu yüzden aralığın ortası (0.05) seçildi.
    min_score: float = 0.82        # A) mutlak eşik
    relative_margin: float = 0.05  # B) en iyi skora göre göreli eşik


def load_settings() -> Settings:
    """Ortam değişkenlerini okuyarak ayar nesnesi üretir."""
    defaults = Settings()
    return Settings(
        model_name=os.getenv("EMBEDDING_MODEL", defaults.model_name),
        data_dir=Path(os.getenv("DATA_DIR", str(defaults.data_dir))),
        collection_name=os.getenv("COLLECTION_NAME", defaults.collection_name),
        chunk_size=int(os.getenv("CHUNK_SIZE", defaults.chunk_size)),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", defaults.chunk_overlap)),
        max_file_mb=int(os.getenv("MAX_FILE_MB", defaults.max_file_mb)),
        min_score=float(os.getenv("MIN_SCORE", defaults.min_score)),
        relative_margin=float(os.getenv("RELATIVE_MARGIN", defaults.relative_margin)),
    )
