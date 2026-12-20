"""API'nin giriş/çıkış veri modelleri (Pydantic).

Pydantic, gelen JSON'u otomatik doğrular ve FastAPI bu modellerden
/docs adresindeki Swagger dokümantasyonunu kendiliğinden üretir.
"""

from pydantic import BaseModel, Field


class DocumentOut(BaseModel):
    id: str
    filename: str
    file_type: str
    size_bytes: int
    char_count: int
    chunk_count: int
    uploaded_at: str


class SearchRequest(BaseModel):
    query: str = Field(..., description="Doğal dilde arama metni", examples=["araba fiyatları neden arttı?"])
    top_k: int = Field(5, ge=1, le=20, description="Döndürülecek en fazla sonuç sayısı")
    document_id: str | None = Field(None, description="Yalnızca bu belgede ara (isteğe bağlı)")
    only_relevant: bool = Field(True, description="İlgililik filtresi (mutlak + göreli eşik) uygulansın mı?")


class SearchHit(BaseModel):
    document_id: str
    filename: str
    chunk_index: int
    page: int | None
    text: str
    score: float = Field(..., description="Kosinüs benzerliği (1'e yakın = çok benzer)")


class SearchResponseOut(BaseModel):
    query: str
    took_ms: float
    only_relevant: bool
    filtered_out: int = Field(..., description="Eşik altında kaldığı için gizlenen sonuç sayısı")
    results: list[SearchHit]


class StatsOut(BaseModel):
    status: str
    documents: int
    chunks: int
    model: str
    dimension: int
    min_score: float
    relative_margin: float


class ErrorOut(BaseModel):
    error: str
    detail: str
