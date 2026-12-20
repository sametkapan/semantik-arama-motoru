"""Gerçek embedding modeliyle anlamsal arama testi (yavaş, isteğe bağlı).

Bu test, motorun gerçekten "anlama göre" aradığını doğrular: sorgudaki
kelimeler belgede hiç geçmese bile doğru belge ilk sırada gelmelidir.

Model yüklü değilse (ör. CI ortamı) otomatik olarak atlanır.
Çalıştırmak için:  pytest -m model
"""

import pytest

from app.config import Settings
from app.services.document_repository import DocumentRepository
from app.services.search_service import SearchService
from app.services.vector_store import VectorStore

pytestmark = pytest.mark.model


@pytest.fixture(scope="module")
def real_embedder():
    pytest.importorskip("sentence_transformers")
    from app.services.embedder import SentenceTransformerEmbedder

    try:
        return SentenceTransformerEmbedder(Settings().model_name)
    except Exception as exc:  # internet yoksa model indirilemez
        pytest.skip(f"Model yüklenemedi: {exc}")


@pytest.fixture
def semantic_service(tmp_path, real_embedder):
    settings = Settings(data_dir=tmp_path / "data")
    svc = SearchService(
        settings=settings,
        embedder=real_embedder,
        vector_store=VectorStore(settings.data_dir / "chroma", settings.collection_name),
        repository=DocumentRepository(settings.data_dir / "documents.db"),
    )
    svc.ingest("otomobil.txt", "Otomobil fiyatları son bir yılda döviz kuru nedeniyle ciddi şekilde yükseldi.".encode())
    svc.ingest("saglik.txt", "Düzenli yürüyüş kalp sağlığını korur ve stresi azaltır.".encode())
    svc.ingest("uzay.txt", "Jüpiter, Güneş sisteminin en büyük gezegenidir.".encode())
    return svc


@pytest.mark.parametrize(
    "query, expected",
    [
        ("araba neden pahalandı", "otomobil.txt"),            # 'araba' ≠ 'otomobil'
        ("spor yapmanın faydaları", "saglik.txt"),            # 'spor' belgede geçmiyor
        ("en büyük gök cismi hangisi", "uzay.txt"),
        ("why did car prices go up", "otomobil.txt"),         # diller arası arama
    ],
)
def test_finds_meaning_without_shared_words(semantic_service, query, expected):
    top = semantic_service.search(query, top_k=1).results[0]
    assert top.filename == expected
