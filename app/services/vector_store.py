"""ChromaDB vektör veritabanı katmanı.

ChromaDB ne yapar?
- Her belge parçasının vektörünü, metnini ve üst verisini (metadata) diske kaydeder.
- Bir sorgu vektörü verildiğinde en yakın k vektörü bulur.

Bunu hızlı yapmak için HNSW (Hierarchical Navigable Small World) indeksi kullanır:
Tüm vektörlerle tek tek karşılaştırmak (brute force) yerine, vektörleri çok
katmanlı bir "komşuluk grafiği"nde tutar ve grafikte gezinerek en yakınlara
hızla ulaşır. Bu bir Yaklaşık En Yakın Komşu (ANN) yöntemidir: çok küçük bir
doğruluk kaybı karşılığında büyük hız kazancı sağlar.

Uzaklık ölçüsü olarak kosinüs seçilmiştir:
    kosinüs uzaklığı = 1 - kosinüs benzerliği
Arayüzde gösterilen "benzerlik skoru" = 1 - uzaklık.
"""

from dataclasses import dataclass
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings


@dataclass
class ChunkHit:
    chunk_id: str
    document_id: str
    filename: str
    chunk_index: int
    page: int | None
    text: str
    score: float


class VectorStore:
    def __init__(self, path: Path, collection_name: str):
        path.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=str(path), settings=ChromaSettings(anonymized_telemetry=False)
        )
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            configuration={"hnsw": {"space": "cosine"}},
            # Vektörleri kendimiz üretiyoruz; Chroma'nın varsayılan modelini kapatıyoruz
            embedding_function=None,
        )

    def add_chunks(
        self,
        document_id: str,
        filename: str,
        chunks: list[str],
        pages: list[int | None],
        embeddings: list[list[float]],
    ) -> None:
        ids = [f"{document_id}:{i}" for i in range(len(chunks))]
        metadatas = []
        for i, page in enumerate(pages):
            meta = {"document_id": document_id, "filename": filename, "chunk_index": i}
            if page is not None:  # Chroma metadata'da None değer kabul etmez
                meta["page"] = page
            metadatas.append(meta)
        self._collection.add(ids=ids, embeddings=embeddings, documents=chunks, metadatas=metadatas)

    def query(self, embedding: list[float], top_k: int, document_id: str | None = None) -> list[ChunkHit]:
        if self._collection.count() == 0:
            return []
        result = self._collection.query(
            query_embeddings=[embedding],
            n_results=min(top_k, self._collection.count()),
            where={"document_id": document_id} if document_id else None,
            include=["documents", "metadatas", "distances"],
        )
        hits = []
        for chunk_id, text, meta, distance in zip(
            result["ids"][0], result["documents"][0], result["metadatas"][0], result["distances"][0]
        ):
            hits.append(
                ChunkHit(
                    chunk_id=chunk_id,
                    document_id=meta["document_id"],
                    filename=meta["filename"],
                    chunk_index=int(meta["chunk_index"]),
                    page=meta.get("page"),
                    text=text,
                    score=round(1.0 - float(distance), 4),
                )
            )
        return hits

    def delete_document(self, document_id: str) -> None:
        self._collection.delete(where={"document_id": document_id})

    def count(self) -> int:
        return self._collection.count()
