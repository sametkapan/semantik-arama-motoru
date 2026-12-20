"""Birim testleri: dosyalardan metin çıkarma."""

import io
from pathlib import Path

import pytest
from docx import Document

from app.exceptions import ExtractionError, UnsupportedFileTypeError
from app.services.extractor import extract_sections

FIXTURES = Path(__file__).parent / "fixtures"


def test_txt_utf8():
    sections = extract_sections("not.txt", "Çağrı şöyle dedi: ığüöçş".encode("utf-8"))
    assert sections[0].text == "Çağrı şöyle dedi: ığüöçş"


def test_txt_windows_turkish_encoding():
    # Eski Windows Not Defteri dosyaları cp1254 kodlamasında olabilir
    sections = extract_sections("eski.txt", "Işık ve gölge".encode("cp1254"))
    assert sections[0].text == "Işık ve gölge"


def test_markdown_is_read_as_text():
    sections = extract_sections("README.MD", b"# Baslik\n\n## Alt baslik\nIcerik")
    assert sections[0].text == "Baslik\n\nAlt baslik\nIcerik"


def test_docx_paragraphs_and_tables():
    doc = Document()
    doc.add_paragraph("Birinci paragraf.")
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Hücre A"
    table.cell(0, 1).text = "Hücre B"
    buffer = io.BytesIO()
    doc.save(buffer)

    text = extract_sections("rapor.docx", buffer.getvalue())[0].text
    assert "Birinci paragraf." in text
    assert "Hücre A | Hücre B" in text


def test_pdf_keeps_page_numbers():
    sections = extract_sections("ornek.pdf", (FIXTURES / "two_pages.pdf").read_bytes())
    assert [s.page for s in sections] == [1, 2]
    assert "first page" in sections[0].text.lower()
    assert "second page" in sections[1].text.lower()


def test_unsupported_extension_raises():
    with pytest.raises(UnsupportedFileTypeError):
        extract_sections("resim.png", b"\x89PNG")


def test_corrupt_pdf_raises_extraction_error():
    with pytest.raises(ExtractionError):
        extract_sections("bozuk.pdf", b"bu bir pdf degil")
