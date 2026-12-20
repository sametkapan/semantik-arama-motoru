"""Entegrasyon testleri: SearchService + gerçek ChromaDB + gerçek SQLite.

Yalnızca embedding modeli sahte (HashingEmbedder); diğer tüm bileşenler gerçek
ve geçici bir klasörde birlikte çalışır.
"""

import pytest

from app.exceptions import (
    DocumentNotFoundError,
    DuplicateDocumentError,
    EmptyDocumentError,
    FileTooLargeError,
    InvalidQueryError,
)
from tests.conftest import ASTRONOMY, COOKING, make_service


def test_ingest_creates_document_and_chunks(service):
    record = service.ingest("astronomi.txt", ASTRONOMY)
    assert record.chunk_count >= 1
    assert record.file_type == "txt"
    assert service.stats()["chunks"] == record.chunk_count
    assert service.list_documents()[0].id == record.id


def test_search_returns_most_relevant_document_first(service):
    service.ingest("astronomi.txt", ASTRONOMY)
    service.ingest("yemek.txt", COOKING)
    response = service.search("mercimek çorbası nasıl yapılır", top_k=2)
    assert response.results[0].filename == "yemek.txt"
    # Skorlar büyükten küçüğe sıralı olmalı
    scores = [r.score for r in response.results]
    assert scores == sorted(scores, reverse=True)


def test_search_can_be_limited_to_one_document(service):
    service.ingest("astronomi.txt", ASTRONOMY)
    cooking = service.ingest("yemek.txt", COOKING)
    response = service.search("gezegen", top_k=5, document_id=cooking.id)
    assert {r.document_id for r in response.results} == {cooking.id}


def test_duplicate_upload_is_rejected(service):
    service.ingest("a.txt", ASTRONOMY)
    with pytest.raises(DuplicateDocumentError):
        service.ingest("ayni_icerik_farkli_ad.txt", ASTRONOMY)


def test_empty_and_whitespace_documents_are_rejected(service):
    with pytest.raises(EmptyDocumentError):
        service.ingest("bos.txt", b"")
    with pytest.raises(EmptyDocumentError):
        service.ingest("bosluk.txt", b"   \n\n   ")


def test_too_large_file_is_rejected(service):
    with pytest.raises(FileTooLargeError):
        service.ingest("buyuk.txt", b"a" * (1024 * 1024 + 1))  # sınır 1 MB


@pytest.mark.parametrize("query", ["", "   ", "x" * 501])
def test_invalid_queries_are_rejected(service, query):
    with pytest.raises(InvalidQueryError):
        service.search(query)


def test_invalid_top_k_is_rejected(service):
    with pytest.raises(InvalidQueryError):
        service.search("gezegen", top_k=100)


def test_delete_removes_document_from_search(service):
    record = service.ingest("astronomi.txt", ASTRONOMY)
    service.delete_document(record.id)
    assert service.list_documents() == []
    assert service.search("gezegen").results == []
    with pytest.raises(DocumentNotFoundError):
        service.delete_document(record.id)


def test_data_persists_after_restart(settings):
    first = make_service(settings)
    record = first.ingest("astronomi.txt", ASTRONOMY)

    # Uygulama yeniden başlatılmış gibi yeni bir servis nesnesi oluştur
    second = make_service(settings)
    assert second.get_document(record.id).filename == "astronomi.txt"
    assert second.search("Jüpiter gezegen").results[0].document_id == record.id


def test_failed_metadata_write_rolls_back_vectors(service, monkeypatch):
    def broken_add(_record):
        raise RuntimeError("disk dolu")

    monkeypatch.setattr(service.repository, "add", broken_add)
    with pytest.raises(RuntimeError):
        service.ingest("astronomi.txt", ASTRONOMY)
    # ChromaDB'ye eklenen parçalar geri alınmış olmalı (tutarlılık)
    assert service.vector_store.count() == 0
