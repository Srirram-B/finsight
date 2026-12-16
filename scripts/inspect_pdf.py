"""Look inside a real PDF the way FinSight sees it:

    uv run python -m scripts.inspect_pdf "C:\\path\\to\\report.pdf"          (summary + page 1)
    uv run python -m scripts.inspect_pdf "C:\\path\\to\\report.pdf" 49       (show page 49)

Try a page with a table to see what basic PDF reading does to it.
"""

import sys

from app.ingest.pdf_parser import parse_pdf


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit('Usage: uv run python -m scripts.inspect_pdf "<file.pdf>" [page number]')
    pages = parse_pdf(sys.argv[1])
    wanted = int(sys.argv[2]) if len(sys.argv) > 2 else pages[0].number

    total_chars = sum(len(p.text) for p in pages)
    print(f"Pages with text: {len(pages)}   (last page number: {pages[-1].number})")
    print(f"Total characters: {total_chars:,}   (average {total_chars // len(pages):,} per page)")

    page = next((p for p in pages if p.number == wanted), None)
    if page is None:
        print(f"\nPage {wanted} has no text (or does not exist).")
        return
    print(f"\n--- Page {page.number} ({len(page.text):,} characters) ---")
    print(page.text[:1500] + (" ..." if len(page.text) > 1500 else ""))


if __name__ == "__main__":
    main()
