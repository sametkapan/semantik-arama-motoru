"""İş mantığı katmanı (Service Layer).

Bu sınıf uygulamanın "beyni"dir: API'den gelen istekleri alır, diğer
bileşenleri (çıkarıcı, parçalayıcı, embedder, vektör deposu, belge deposu)
doğru sırayla çağırır. API katmanı HTTP ile, bu katman iş kurallarıyla ilgilenir.

Belge yükleme akışı (ingest):
    dosya → doğrulama → metin çıkarma → parçalama → embedding → ChromaDB + SQLite

Arama akışı (search):
    sorgu → doğrulama → sorgu embedding'i → ChromaDB'de en yakın k parça → sonuç
"""

import hashlib
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from app.config import Settings
from app.exceptions import (
    DocumentNotFoundError,
    DuplicateDocumentError,
    EmptyDocumentError,
    FileTooLargeError,
    InvalidQueryError,
)
from app.services.chunker import chunk_text
from app.services.document_repository import DocumentRecord, DocumentRepository
from app.services.embedder import Embedder
from app.services.extractor import extract_sections, get_extension
from app.services.relevance import filter_relevant
from app.services.vector_store import ChunkHit, VectorStore


@dataclass
class SearchResponse:
    query: str
    took_ms: float
    results: list[ChunkHit]
    only_relevant: bool = True
    filtered_out: int = 0  # ilgililik filtresiyle gizlenen sonuç sayısı


class SearchService:
    def __init__(
        self,
        settings: Settings,
        embedder: Embedder,
        vector_store: VectorStore,
        repository: DocumentRepository,
    ):
        self.settings = settings
        self.embedder = embedder
        self.vector_store = vector_store
        self.repository = repository

    # ------------------------------------------------------------------ yükleme
    def ingest(self, filename: str, content: bytes) -> DocumentRecord:
        max_bytes = self.settings.max_file_mb * 1024 * 1024
        if len(content) > max_bytes:
            raise FileTooLargeError(f"Dosya {self.settings.max_file_mb} MB sınırını aşıyor.")
        if not content:
            raise EmptyDocumentError("Dosya boş.")

        # Aynı içerik ikinci kez yüklenmesin: içeriğin SHA-256 özeti (parmak izi) alınır.
        sha256 = hashlib.sha256(content).hexdigest()
        existing = self.repository.get_by_hash(sha256)
        if existing:
            raise DuplicateDocumentError(f"Bu belge zaten yüklü: '{existing.filename}'.")

        sections = extract_sections(filename, content)

        chunks: list[str] = []
        pages: list[int | None] = []
        for section in sections:
            for chunk in chunk_text(section.text, self.settings.chunk_size, self.settings.chunk_overlap):
                chunks.append(chunk)
                pages.append(section.page)

        if not chunks:
            raise EmptyDocumentError(
                f"'{filename}' içinde okunabilir metin bulunamadı (taranmış/görsel PDF olabilir)."
            )

        embeddings = self.embedder.embed_documents(chunks)

        record = DocumentRecord(
            id=uuid.uuid4().hex[:12],
            filename=filename,
            file_type=get_extension(filename).lstrip("."),
            sha256=sha256,
            size_bytes=len(content),
            char_count=sum(len(s.text) for s in sections),
            chunk_count=len(chunks),
            uploaded_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )

        self.vector_store.add_chunks(record.id, filename, chunks, pages, embeddings)
        try:
            self.repository.add(record)
        except Exception:
            # Telafi (compensation): SQLite'a yazılamazsa ChromaDB'ye eklenenleri geri al,
            # böylece iki veritabanı tutarsız kalmaz.
            self.vector_store.delete_document(record.id)
            raise
        return record

    # ------------------------------------------------------------------ arama
    def search(
        self,
        query: str,
        top_k: int | None = None,
        document_id: str | None = None,
        only_relevant: bool = True,
    ) -> SearchResponse:
        query = (query or "").strip()
        if not query:
            raise InvalidQueryError("Arama metni boş olamaz.")
        if len(query) > self.settings.max_query_chars:
            raise InvalidQueryError(f"Arama metni en fazla {self.settings.max_query_chars} karakter olabilir.")

        top_k = top_k or self.settings.default_top_k
        if not 1 <= top_k <= self.settings.max_top_k:
            raise InvalidQueryError(f"Sonuç sayısı 1 ile {self.settings.max_top_k} arasında olmalı.")
        if document_id and not self.repository.get(document_id):
            raise DocumentNotFoundError(f"'{document_id}' kimlikli belge bulunamadı.")

        start = time.perf_counter()
        query_vector = self.embedder.embed_query(query)
        hits = self.vector_store.query(query_vector, top_k, document_id)
        results = hits
        if only_relevant:
            results = filter_relevant(hits, self.settings.min_score, self.settings.relative_margin)
        took_ms = round((time.perf_counter() - start) * 1000, 1)
        return SearchResponse(
            query=query,
            took_ms=took_ms,
            results=results,
            only_relevant=only_relevant,
            filtered_out=len(hits) - len(results),
        )

    # ------------------------------------------------------------------ belge yönetimi
    def list_documents(self) -> list[DocumentRecord]:
        return self.repository.list_all()

    def get_document(self, document_id: str) -> DocumentRecord:
        record = self.repository.get(document_id)
        if not record:
            raise DocumentNotFoundError(f"'{document_id}' kimlikli belge bulunamadı.")
        return record

    def delete_document(self, document_id: str) -> None:
        self.get_document(document_id)  # yoksa 404
        self.vector_store.delete_document(document_id)
        self.repository.delete(document_id)

    def stats(self) -> dict:
        return {
            "documents": len(self.repository.list_all()),
            "chunks": self.vector_store.count(),
            "model": self.embedder.model_name,
            "dimension": self.embedder.dimension,
            "min_score": self.settings.min_score,
            "relative_margin": self.settings.relative_margin,
        }


def build_default_service(settings: Settings) -> SearchService:
    """Gerçek bileşenlerle servis oluşturur (uygulama çalışırken kullanılır)."""
    from app.services.embedder import SentenceTransformerEmbedder

    return SearchService(
        settings=settings,
        embedder=SentenceTransformerEmbedder(settings.model_name),
        vector_store=VectorStore(settings.data_dir / "chroma", settings.collection_name),
        repository=DocumentRepository(settings.data_dir / "documents.db"),
    )
