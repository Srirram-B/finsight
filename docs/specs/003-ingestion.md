# 003 — Ingestion (PDF → searchable chunks)
Status: Approved · 2026-12-15

## 1. Purpose
Turn an annual report PDF into stored, searchable chunks with exact page numbers.

## 2. Interface
- parse_pdf(path) -> list[Page(number, text)]                       app/ingest/pdf_parser.py
    - number = PDF page number (1-based, D12); whitespace cleaned; empty pages skipped
    - IngestError if the file is missing, not a PDF, or has no text at all (scanned)
- chunk_pages(pages, max_tokens=300, overlap_tokens=50) -> list[ChunkInput]   app/ingest/chunker.py
    - whole sentences, size counted with the bge tokenizer (D10)
    - a sentence longer than max_tokens is split by words (rare)
    - chunks never cross a page boundary
- ingest_pdf(path, company, fiscal_year) -> IngestReport(document_id, pages, chunks, seconds)
                                                                      app/ingest/service.py
    - one transaction: document + all chunks, or nothing
    - same filename already stored → old one deleted first (D11)
- CLI: scripts/ingest.py <pdf> --company TCS --year FY24
       scripts/ask_report.py "question"   (search, top 5 with page numbers)
       scripts/inspect_pdf.py <pdf> [page] (see a page as FinSight reads it)

## 3. Acceptance tests
- T1. a generated 3-page PDF → 3 Page objects numbered 1, 2, 3 with their text.
- T2. an empty page is skipped, but later pages keep their real numbers.
- T3. a file that is not a PDF → IngestError.
- T4. no chunk is longer than max_tokens.
- T5. no chunk mixes text from two pages.                          (written by Sriram)
- T6. every sentence of the input appears in at least one chunk (nothing lost).
- T7. two consecutive chunks on the same page share overlapping text.
- T8. ingest a generated PDF → document + chunks in the database; search finds a fact with the right page.
- T9. ingesting the same file twice → still one document, same chunk count.

## 4. Out of scope (for now)
- Tables with rows and columns (Docling, Week 2).
- Scanned PDFs / OCR.
- Removing repeated headers and footers (after we see a real report).
- Upload over HTTP and the /ask endpoint (Day 4).
