"""Load a PDF report into FinSight:

    uv run python -m scripts.ingest "C:\\path\\to\\report.pdf" --company TCS --year FY26
"""

import argparse
import asyncio

from app.db.session import SessionLocal
from app.ingest.pdf_parser import IngestError
from app.ingest.service import ingest_pdf


def show_progress(done: int, total: int) -> None:
    print(f"\r  embedded and saved {done:,} / {total:,} chunks ({done / total:.0%})", end="", flush=True)


async def main() -> None:
    parser = argparse.ArgumentParser(description="Load a PDF report into FinSight.")
    parser.add_argument("pdf", help="path to the PDF file")
    parser.add_argument("--company", required=True, help='e.g. "TCS"')
    parser.add_argument("--year", required=True, help='fiscal year, e.g. "FY26"')
    args = parser.parse_args()

    print(f"Reading and chunking {args.pdf} ...")
    try:
        async with SessionLocal() as session:
            report = await ingest_pdf(session, args.pdf, args.company, args.year, on_progress=show_progress)
    except IngestError as exc:
        raise SystemExit(f"Could not load the report: {exc}") from exc

    print(f"\n\nDone: {report.filename}")
    print(f"  pages with text: {report.pages:,}")
    print(f"  chunks stored:   {report.chunks:,}")
    print(f"  time:            {report.seconds:.0f} s  ({report.chunks / report.seconds:.0f} chunks per second)")


if __name__ == "__main__":
    asyncio.run(main())
