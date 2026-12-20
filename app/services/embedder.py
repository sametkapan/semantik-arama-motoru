"""Metni vektöre (embedding) dönüştürme.

Embedding: Bir metnin anlamını temsil eden sabit uzunlukta sayı dizisi.
Anlamca yakın metinlerin vektörleri uzayda birbirine yakın düşer
("araba" ile "otomobil" kelimeleri farklı olsa da vektörleri yakındır).

Kullanılan model: intfloat/multilingual-e5-small
- 384 boyutlu vektör üretir
- Türkçe dahil ~100 dili destekler
- E5 ailesi arama için eğitilmiştir ve iki ön ek bekler:
    "query: "   → kullanıcının sorgusu
    "passage: " → aranacak belge parçaları
  Bu asimetrik yapı, kısa bir soruyu uzun bir paragrafla eşleştirmede
  modelin daha iyi sonuç vermesini sağlar.
"""

from typing import Protocol


class Embedder(Protocol):
    """Her embedding sağlayıcısının uyması gereken arayüz.

    SearchService yalnızca bu arayüze bağımlıdır; böylece testlerde gerçek model
    yerine hızlı bir sahte (fake) embedder verilebilir (Dependency Injection).
    """

    model_name: str
    dimension: int

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class SentenceTransformerEmbedder:
    def __init__(self, model_name: str, batch_size: int = 32):
        # Ağır kütüphane yalnızca gerçekten gerektiğinde yüklenir (testler hızlı kalır)
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self.batch_size = batch_size
        self._model = SentenceTransformer(model_name)
        # sentence-transformers'ın yeni sürümlerinde metodun adı değişti;
        # hem yeni hem eski sürümlerle uyumlu kalmak için önce yeni ad denenir.
        get_dimension = getattr(self._model, "get_embedding_dimension", None) or getattr(
            self._model, "get_sentence_embedding_dimension"
        )
        self.dimension = get_dimension()
        self._use_e5_prefix = "e5" in model_name.lower()

    def _encode(self, texts: list[str]) -> list[list[float]]:
        vectors = self._model.encode(
            texts,
            batch_size=self.batch_size,
            # Vektörler birim uzunluğa getirilir; böylece kosinüs benzerliği
            # doğrudan iç çarpıma eşit olur ve skorlar karşılaştırılabilir kalır.
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vectors.tolist()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if self._use_e5_prefix:
            texts = [f"passage: {t}" for t in texts]
        return self._encode(texts)

    def embed_query(self, text: str) -> list[float]:
        if self._use_e5_prefix:
            text = f"query: {text}"
        return self._encode([text])[0]
