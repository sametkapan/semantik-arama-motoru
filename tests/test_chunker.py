"""Birim testleri: metin parçalama algoritması."""

import pytest

from app.services.chunker import chunk_text, normalize_text, split_sentences


def test_empty_text_returns_no_chunks():
    assert chunk_text("") == []
    assert chunk_text("   \n\n  ") == []


def test_short_text_is_single_chunk():
    assert chunk_text("Kısa bir metin.", chunk_size=100, overlap=10) == ["Kısa bir metin."]


def test_long_text_respects_chunk_size():
    text = " ".join(f"Bu {i}. cümledir ve test amaçlı yazılmıştır." for i in range(50))
    chunks = chunk_text(text, chunk_size=200, overlap=40)
    assert len(chunks) > 1
    # Son parça, kısa kuyruk eklendiyse en fazla chunk_size + chunk_size/4 olabilir
    assert all(len(c) <= 200 for c in chunks[:-1])
    assert len(chunks[-1]) <= 200 + 200 // 4


def test_consecutive_chunks_overlap():
    text = " ".join(f"Cümle numarası {i} burada." for i in range(30))
    chunks = chunk_text(text, chunk_size=120, overlap=40)
    # Bir önceki parçanın son cümlesi bir sonraki parçanın başında tekrar etmeli
    for prev, nxt in zip(chunks, chunks[1:]):
        last_sentence = split_sentences(prev)[-1]
        assert nxt.startswith(last_sentence)


def test_no_content_lost():
    sentences = [f"Özgün cümle {i}." for i in range(40)]
    chunks = chunk_text(" ".join(sentences), chunk_size=100, overlap=20)
    joined = " ".join(chunks)
    assert all(s in joined for s in sentences)


def test_short_tail_is_merged_into_previous_chunk():
    # Hata kaydı: PDF sayfasının son kısa cümlesi tek başına bir parça oluyordu.
    # Senaryo: iki uzun cümle parçayı neredeyse doldurur, kısa cümle sığmaz ve
    # son uzun cümle overlap'ten büyük olduğu için hiçbir şey taşınmaz.
    first = "Birinci cümle " + "uzun " * 55 + "biter."   # ~295 karakter
    second = "İkinci cümle " + "uzun " * 55 + "biter."   # ~294 karakter
    tail = "Kısa son cümle."
    chunks = chunk_text(f"{first} {second} {tail}", chunk_size=600, overlap=100)
    assert len(chunks) == 1
    assert chunks[0].endswith(tail)


def test_no_chunk_is_shorter_than_minimum():
    text = " ".join(f"Bu {i}. cümle biraz uzunca yazılmış bir test cümlesidir." for i in range(37))
    chunks = chunk_text(text, chunk_size=300, overlap=60)
    assert len(chunks) > 1
    assert all(len(c) >= 300 // 4 for c in chunks)


def test_very_long_sentence_is_hard_split():
    text = "a" * 1000
    chunks = chunk_text(text, chunk_size=300, overlap=50)
    assert len(chunks) >= 4
    assert all(len(c) <= 300 for c in chunks)


def test_normalize_collapses_whitespace():
    assert normalize_text("a   b\r\n\n\n\nc") == "a b\n\nc"


@pytest.mark.parametrize("size, overlap", [(0, 0), (100, 100), (100, -1)])
def test_invalid_parameters_raise(size, overlap):
    with pytest.raises(ValueError):
        chunk_text("metin", chunk_size=size, overlap=overlap)
