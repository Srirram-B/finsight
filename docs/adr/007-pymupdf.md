# ADR-007: PyMuPDF for PDF text extraction (for now)
Status: Accepted · 2026-12-15

- Context: Annual reports are 200–400 page PDFs with real text, multi-column layouts and many tables.
  We need text page by page, with page numbers, fast, free and on CPU.
- Decision: PyMuPDF (`pymupdf`) with plain text extraction, page by page. Revisit in Week 2 with
  Docling for table structure.
- Alternatives: pypdf (BSD licence, slower, weaker extraction); Docling now (better tables, but heavier
  and more to learn before the basics work).
- Consequences: + fast, simple, exact page numbers; − tables come out as flat lines of numbers
  ("Revenue 2,40,893 2,25,458 6.8%") with no column headers; − AGPL licence (fine: the repo is open source).
