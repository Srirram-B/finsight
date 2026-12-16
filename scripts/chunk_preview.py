"""See how a real PDF gets cut into chunks:

    uv run python -m scripts.chunk_preview "C:\\path\\to\\report.pdf"        (statistics + chunks of page 1)
    uv run python -m scripts.chunk_preview "C:\\path\\to\\report.pdf" 49     (chunks of page 49)
"""

import sys
import time

from app.ingest.chunker import chunk_pages, get_token_counter
from app.ingest.pdf_parser import parse_pdf


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit('Usage: uv run python -m scripts.chunk_preview "<file.pdf>" [page number]')

    start = time.perf_counter()
    pages = parse_pdf(sys.argv[1])
    chunks = chunk_pages(pages)
    seconds = time.perf_counter() - start

    count = get_token_counter()
    sizes = [count(chunk.content) for chunk in chunks]
    print(f"Pages with text: {len(pages)}")
    print(f"Chunks: {len(chunks)}   ({len(chunks) / len(pages):.1f} per page, made in {seconds:.1f}s)")
    print(f"Tokens per chunk: smallest {min(sizes)}, average {sum(sizes) // len(sizes)}, largest {max(sizes)}")

    wanted = int(sys.argv[2]) if len(sys.argv) > 2 else pages[0].number
    on_page = [(c, s) for c, s in zip(chunks, sizes) if c.page_number == wanted]
    print(f"\n--- Page {wanted}: {len(on_page)} chunk(s) ---")
    for i, (chunk, size) in enumerate(on_page, start=1):
        print(f"\n[chunk {i}, {size} tokens]\n{chunk.content[:600]}{' ...' if len(chunk.content) > 600 else ''}")


if __name__ == "__main__":
    main()
