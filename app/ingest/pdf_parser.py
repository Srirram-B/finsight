"""PDF reader (spec 003, Component 7): open a PDF and return each page's text with its page number.

Uses PyMuPDF (ADR-007). Page numbers are PDF page numbers, starting at 1 (D12).
"""
import unicodedata
import re
from dataclasses import dataclass
from pathlib import Path


import pymupdf


class IngestError(Exception):
    """The file cannot be turned into text (missing, not a PDF, or no text at all)."""


@dataclass(frozen=True)
class Page:
    number: int  # PDF page number, 1-based: what a PDF viewer shows
    text: str


def clean_text(text: str) -> str:
    """Tidy raw PDF text so sentences read naturally."""
    text = unicodedata.normalize("NFKC", text)  # "ﬁ" → "fi", and other look-alike characters
    text = re.sub(r"-\n(?=[a-z])", "", text)  # re-join words split at a line end: "grow-\nth" -> "growth"
    text = re.sub(r"\s+", " ", text)  # line breaks, tabs, double spaces -> one space
    return text.strip()


def parse_pdf(path: str | Path) -> list[Page]:
    """Return the text of every page that has text. Empty pages are skipped but keep their numbering."""
    path = Path(path)
    if not path.is_file():
        raise IngestError(f"File not found: {path}")

    try:
        document = pymupdf.open(path, filetype="pdf")
    except pymupdf.FileDataError as exc:
        raise IngestError(f"Not a valid PDF: {path.name}") from exc

    pages: list[Page] = []
    with document:
        for number, page in enumerate(document, start=1):
            text = clean_text(page.get_text("text"))
            if text:
                pages.append(Page(number=number, text=text))

    if not pages:
        raise IngestError(f"No text found in {path.name}. Is it a scanned PDF? (needs OCR)")
    return pages
