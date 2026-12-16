"""Acceptance tests for Component 7, the PDF reader (spec 003: T1–T3).

Each test builds its own small PDF, so we know exactly what is on every page.
"""

import pymupdf
import pytest

from app.ingest.pdf_parser import IngestError, clean_text, parse_pdf


def make_pdf(path, pages: list[str]) -> None:
    """Create a PDF with one page per string ('' = an empty page)."""
    document = pymupdf.open()
    for text in pages:
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text)
    document.save(path)
    document.close()


def test_t1_each_page_comes_back_with_its_number(tmp_path) -> None:
    pdf = tmp_path / "report.pdf"
    make_pdf(pdf, ["Revenue grew 12% this year.", "Operating margin fell.", "Attrition dropped."])

    pages = parse_pdf(pdf)

    assert [p.number for p in pages] == [1, 2, 3]
    assert pages[0].text == "Revenue grew 12% this year."
    assert pages[2].text == "Attrition dropped."


def test_t2_empty_page_is_skipped_but_numbering_stays_true(tmp_path) -> None:
    pdf = tmp_path / "report.pdf"
    make_pdf(pdf, ["Cover page", "", "Attrition dropped."])

    pages = parse_pdf(pdf)

    assert [p.number for p in pages] == [1, 3]  # page 2 was empty; page 3 is still called 3


def test_t3_a_file_that_is_not_a_pdf_gives_a_clear_error(tmp_path) -> None:
    fake = tmp_path / "fake.pdf"
    fake.write_text("I am just text pretending to be a PDF")
    with pytest.raises(IngestError, match="Not a valid PDF"):
        parse_pdf(fake)


def test_missing_file_gives_a_clear_error(tmp_path) -> None:
    with pytest.raises(IngestError, match="File not found"):
        parse_pdf(tmp_path / "nope.pdf")


def test_pdf_with_no_text_at_all_is_rejected(tmp_path) -> None:
    pdf = tmp_path / "scanned.pdf"
    make_pdf(pdf, ["", ""])
    with pytest.raises(IngestError, match="No text found"):
        parse_pdf(pdf)


def test_clean_text_rejoins_split_words_and_squashes_spaces() -> None:
    assert clean_text("Strong grow-\nth   continued.\n\nNext") == "Strong growth continued. Next"

def test_ligatures_become_normal_letters() -> None:
    assert clean_text("proﬁt and ﬁnancial") == "profit and financial"
