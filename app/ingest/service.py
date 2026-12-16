"""Ingestion (spec 003, Component 9): PDF in → searchable chunks out, in one transaction.

    read pages (Component 7) → cut chunks (Component 8) → embed + store (Day 1 librarian)
"""

import asyncio
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Document
from app.ingest.chunker import TokenCounter, chunk_pages
from app.ingest.pdf_parser import parse_pdf
from app.rag.embeddings import Embedder, get_embedder
from app.rag.vector_store import VectorStore

BATCH_SIZE = 128  # chunks embedded and saved per step, so big reports show progress

Progress = Callable[[int, int], None]  # (chunks done, chunks total)


@dataclass(frozen=True)
class IngestReport:
    document_id: uuid.UUID
    filename: str
    pages: int
    chunks: int
    seconds: float


async def ingest_pdf(
    session: AsyncSession,
    path: str | Path,
    company: str,
    fiscal_year: str,
    embedder: Embedder | None = None,
    count_tokens: TokenCounter | None = None,
    on_progress: Progress | None = None,
) -> IngestReport:
    start = time.perf_counter()
    path = Path(path)

    # 1. Read and cut. Both are CPU work, so they run in a thread (ADR-003).
    pages = await asyncio.to_thread(parse_pdf, path)
    chunks = await asyncio.to_thread(chunk_pages, pages, 300, 50, count_tokens)

    try:
        # 2. Same file loaded before? Remove it first; its chunks go too (ON DELETE CASCADE). (D11)
        await session.execute(delete(Document).where(Document.filename == path.name))

        # 3. The document's "cover card".
        document = Document(filename=path.name, company=company, fiscal_year=fiscal_year)
        session.add(document)
        await session.flush()  # the database assigns document.id

        # 4. Embed and store the chunks, one batch at a time.
        store = VectorStore(session, embedder or get_embedder())
        for first in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[first : first + BATCH_SIZE]
            await store.add_chunks(document.id, batch, start_index=first)
            if on_progress:
                on_progress(first + len(batch), len(chunks))

        # 5. Everything worked: save it all at once.
        await session.commit()
    except Exception:
        # Anything failed: undo everything, so no half-loaded report is left behind.
        await session.rollback()
        raise

    return IngestReport(
        document_id=document.id,
        filename=path.name,
        pages=len(pages),
        chunks=len(chunks),
        seconds=time.perf_counter() - start,
    )
