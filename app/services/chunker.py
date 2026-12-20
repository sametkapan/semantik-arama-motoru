"""Metni örtüşmeli (overlapping) parçalara bölme.

NEDEN PARÇALIYORUZ?
1) Embedding modellerinin bir giriş uzunluğu sınırı vardır (e5-small: 512 token).
   Uzun bir belge tek seferde verilirse sonu kesilir ve kaybolur.
2) Tek bir vektör 20 sayfalık bir belgenin anlamını iyi temsil edemez; anlamlar
   "ortalanır". Küçük parçalar daha keskin eşleşme sağlar.
3) Kullanıcıya belgenin tamamı yerine ilgili paragraf gösterilebilir.

NEDEN ÖRTÜŞME (OVERLAP)?
Bir fikir iki parçanın sınırına denk gelirse ikiye bölünür. Önceki parçanın son
cümlelerini sonraki parçanın başına da koyarak bağlamın kopmasını önleriz.

ALGORİTMA:
- Metin temizlenir ve cümlelere ayrılır.
- Cümleler, parça boyutu (chunk_size) dolana kadar art arda eklenir.
- Yeni parçaya geçerken önceki parçanın sonundaki, toplamı overlap'i
  geçmeyen cümleler yeni parçanın başına taşınır.
- chunk_size'dan uzun tek bir cümle varsa karakter bazında bölünür.
- Sona kalan yeni içerik çok kısaysa (varsayılan: chunk_size'ın dörtte biri)
  ayrı parça yapılmaz, bir önceki parçaya eklenir. Tek cümlelik parçalar
  bağlamdan yoksun kaldığı için alakasız sorgularda yanıltıcı yüksek skor alıyordu.
"""

import re

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?…])\s+")
_WHITESPACE = re.compile(r"[ \t]+")


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _WHITESPACE.sub(" ", text)
    text = re.sub(r"\n{2,}", "\n\n", text)
    return text.strip()


def split_sentences(text: str) -> list[str]:
    sentences: list[str] = []
    # Paragraf sınırları da doğal bölme noktalarıdır
    for paragraph in text.split("\n\n"):
        paragraph = paragraph.replace("\n", " ").strip()
        if paragraph:
            sentences.extend(s.strip() for s in _SENTENCE_SPLIT.split(paragraph) if s.strip())
    return sentences


def _hard_split(sentence: str, size: int, overlap: int) -> list[str]:
    step = size - overlap
    return [sentence[i : i + size] for i in range(0, len(sentence), step) if sentence[i : i + size].strip()]


def chunk_text(
    text: str, chunk_size: int = 600, overlap: int = 100, min_chunk_chars: int | None = None
) -> list[str]:
    if chunk_size <= 0:
        raise ValueError("chunk_size pozitif olmalı")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap 0 ile chunk_size arasında olmalı")
    if min_chunk_chars is None:
        min_chunk_chars = chunk_size // 4

    text = normalize_text(text)
    if not text:
        return []

    # Çok uzun cümleleri önceden böl
    units: list[str] = []
    for sentence in split_sentences(text):
        if len(sentence) > chunk_size:
            units.extend(_hard_split(sentence, chunk_size, overlap))
        else:
            units.append(sentence)

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    carried_count = 0  # current'ın başındaki, önceki parçadan taşınan cümle sayısı

    for unit in units:
        added_len = len(unit) + (1 if current else 0)
        if current and current_len + added_len > chunk_size:
            chunks.append(" ".join(current))
            # Örtüşme: sondan geriye doğru, overlap'i aşmayan cümleleri taşı
            carried: list[str] = []
            carried_len = 0
            for prev in reversed(current):
                if carried_len + len(prev) + 1 > overlap:
                    break
                carried.insert(0, prev)
                carried_len += len(prev) + 1
            # Taşınan kısım + yeni cümle sığmıyorsa örtüşmeyi bırak
            if carried_len + len(unit) > chunk_size:
                carried, carried_len = [], 0
            current = carried
            carried_count = len(carried)
            current_len = max(carried_len - 1, 0)
            added_len = len(unit) + (1 if current else 0)
        current.append(unit)
        current_len += added_len

    if current:
        new_part = " ".join(current[carried_count:])
        if chunks and len(new_part) < min_chunk_chars:
            # Kısa kuyruk: ayrı parça yapma, önceki parçaya ekle
            chunks[-1] = f"{chunks[-1]} {new_part}"
        else:
            chunks.append(" ".join(current))
    return chunks
