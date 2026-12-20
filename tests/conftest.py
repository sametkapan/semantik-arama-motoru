"""Testlerde ortak kullanılan hazırlıklar (pytest fixture'ları).

Gerçek embedding modeli ~470 MB'tır ve yavaştır. Birim/entegrasyon testlerinde
onun yerine HashingEmbedder adlı sahte (fake) bir embedder kullanılır:
kelimeleri sabit bir vektör boyutuna "hash"leyerek deterministik vektör üretir.
Böylece testler internetsiz, saniyeler içinde ve her seferinde aynı sonuçla çalışır.
Bu, SearchService'in Embedder arayüzüne bağımlı olmasının (Dependency Injection)
sağladığı avantajdır.
"""

import hashlib
import math
import re

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.document_repository import DocumentRepository
from app.services.search_service import SearchService
from app.services.vector_store import VectorStore


class HashingEmbedder:
    model_name = "test-hashing-embedder"
    dimension = 256

    def _vector(self, text: str) -> list[float]:
        vec = [0.0] * self.dimension
        for token in re.findall(r"\w+", text.lower()):
            index = int(hashlib.md5(token.encode()).hexdigest(), 16) % self.dimension
            vec[index] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)


@pytest.fixture
def settings(tmp_path) -> Settings:
    # Sahte embedder'ın skorları gerçek modelden çok farklıdır; bu yüzden genel testlerde
    # ilgililik filtresi kapatılır (min_score=0, relative_margin=1). Filtrenin kendisi
    # test_relevance.py'de kontrollü skorlarla ayrıca test edilir.
    return Settings(
        data_dir=tmp_path / "data", chunk_size=200, chunk_overlap=40, max_file_mb=1,
        min_score=0.0, relative_margin=1.0,
    )


def make_service(settings: Settings) -> SearchService:
    return SearchService(
        settings=settings,
        embedder=HashingEmbedder(),
        vector_store=VectorStore(settings.data_dir / "chroma", settings.collection_name),
        repository=DocumentRepository(settings.data_dir / "documents.db"),
    )


@pytest.fixture
def service(settings) -> SearchService:
    return make_service(settings)


@pytest.fixture
def client(service) -> TestClient:
    with TestClient(create_app(service)) as c:
        yield c


# Örnek belge içerikleri
ASTRONOMY = (
    "Güneş sistemi sekiz gezegenden oluşur. Jüpiter en büyük gezegendir. "
    "Mars kızıl gezegen olarak bilinir ve yüzeyinde demir oksit bulunur."
).encode("utf-8")

COOKING = (
    "Mercimek çorbası için kırmızı mercimek, soğan ve havuç gerekir. "
    "Malzemeler haşlanır, blenderdan geçirilir ve tereyağlı sos eklenir."
).encode("utf-8")
