"""Belge kayıtlarının (üst bilgilerinin) SQLite'ta saklanması.

NEDEN AYRI BİR VERİTABANI?
ChromaDB parçaları (chunk) ve vektörlerini tutar. Ama "hangi belgeler yüklendi,
ne zaman yüklendi, kaç parçaya bölündü, aynı dosya daha önce yüklendi mi?"
gibi belge düzeyindeki bilgiler ilişkisel bir tabloda daha doğal durur.
SQLite Python'la birlikte gelir, kurulum gerektirmez ve tek bir dosyadır.

Veri modeli:  Document (1) ──< (N) Chunk
    documents tablosu SQLite'ta, chunk'lar ChromaDB'de; chunk.document_id ile bağlanır.
"""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id           TEXT PRIMARY KEY,
    filename     TEXT NOT NULL,
    file_type    TEXT NOT NULL,
    sha256       TEXT NOT NULL UNIQUE,
    size_bytes   INTEGER NOT NULL,
    char_count   INTEGER NOT NULL,
    chunk_count  INTEGER NOT NULL,
    uploaded_at  TEXT NOT NULL
);
"""


@dataclass
class DocumentRecord:
    id: str
    filename: str
    file_type: str
    sha256: str
    size_bytes: int
    char_count: int
    chunk_count: int
    uploaded_at: str


class DocumentRepository:
    def __init__(self, db_path: Path):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._db_path = db_path
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        # Her işlemde bağlantı açılır, işlem onaylanır (commit) ve kapatılır.
        # Hata olursa değişiklikler geri alınır (rollback).
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def add(self, record: DocumentRecord) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO documents VALUES (:id, :filename, :file_type, :sha256, "
                ":size_bytes, :char_count, :chunk_count, :uploaded_at)",
                record.__dict__,
            )

    def get(self, document_id: str) -> DocumentRecord | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
        return DocumentRecord(**dict(row)) if row else None

    def get_by_hash(self, sha256: str) -> DocumentRecord | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM documents WHERE sha256 = ?", (sha256,)).fetchone()
        return DocumentRecord(**dict(row)) if row else None

    def list_all(self) -> list[DocumentRecord]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM documents ORDER BY uploaded_at DESC").fetchall()
        return [DocumentRecord(**dict(r)) for r in rows]

    def delete(self, document_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))
        return cur.rowcount > 0
