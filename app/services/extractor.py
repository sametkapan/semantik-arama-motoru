"""Belgelerden düz metin çıkarma.

Desteklenen türler: .txt, .md, .pdf, .docx
Her belge "bölüm" (Section) listesine dönüştürülür. PDF'te her sayfa ayrı bir
bölümdür; böylece arama sonucunda "Sayfa 3" gibi kaynak bilgisi gösterilebilir.
"""

import io
import re
from dataclasses import dataclass
from pathlib import Path

from app.exceptions import ExtractionError, UnsupportedFileTypeError

SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx"}


@dataclass
class Section:
    text: str
    page: int | None = None  # Sayfa numarası (yalnızca PDF için)


def get_extension(filename: str) -> str:
    return Path(filename).suffix.lower()


def extract_sections(filename: str, content: bytes) -> list[Section]:
    """Dosya uzantısına göre doğru okuyucuyu seçer."""
    ext = get_extension(filename)
    if ext not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileTypeError(
            f"'{ext or 'uzantısız'}' türü desteklenmiyor. "
            f"Desteklenen türler: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )
    try:
        if ext == ".txt":
            return [Section(text=_decode_text(content))]
        if ext == ".md":
            # Markdown başlık işaretleri (#, ##) aramada anlam taşımaz; temizlenir
            text = re.sub(r"^#{1,6}\s*", "", _decode_text(content), flags=re.MULTILINE)
            return [Section(text=text)]
        if ext == ".pdf":
            return _extract_pdf(content)
        return _extract_docx(content)
    except UnsupportedFileTypeError:
        raise
    except Exception as exc:  # Bozuk dosya, şifreli PDF vb.
        raise ExtractionError(f"'{filename}' okunamadı: dosya bozuk olabilir.") from exc


def _decode_text(content: bytes) -> str:
    # Önce UTF-8 denenir. Windows'ta Not Defteri ile kaydedilmiş eski Türkçe
    # dosyalar cp1254 (Windows-Türkçe) kodlamasında olabilir; ikinci deneme budur.
    for encoding in ("utf-8-sig", "cp1254"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    return content.decode("utf-8", errors="replace")


def _extract_pdf(content: bytes) -> list[Section]:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(content))
    sections = []
    for page_no, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            sections.append(Section(text=text, page=page_no))
    return sections


def _extract_docx(content: bytes) -> list[Section]:
    from docx import Document

    doc = Document(io.BytesIO(content))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    # Tablolardaki metin de aranabilsin
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                paragraphs.append(" | ".join(cells))
    return [Section(text="\n\n".join(paragraphs))]
