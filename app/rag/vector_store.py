"""The librarian: store chunks with their embeddings, and find the closest ones to a question
(spec 001, section 3: VectorStore.add_chunks and VectorStore.search).
"""

import asyncio
import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Chunk, Document
from app.rag.embeddings import Embedder


@dataclass(frozen=True)
class ChunkInput:
    """A piece of text to store, and the page it came from."""

    content: str
    page_number: int


@dataclass(frozen=True)
class SearchResult:
    """One search hit: the text for the LLM, the source for the citation, the score for confidence."""

    chunk_id: uuid.UUID
    content: str
    page_number: int
    filename: str
    company: str
    fiscal_year: str
    score: float  # cosine similarity: higher = closer in meaning


class VectorStore:
    def __init__(self, session: AsyncSession, embedder: Embedder) -> None:
        self._session = session
        self._embedder = embedder

    async def add_chunks(
        self, document_id: uuid.UUID, chunks: list[ChunkInput], start_index: int = 0
    ) -> list[uuid.UUID]:
        """Embed the chunks and add them to the session. The caller commits (one transaction per upload).

        start_index: position of the first chunk in the document, so batches keep counting (0, 1, 2, ...).
        """
        if not chunks:
            return []

        # Embedding is heavy CPU work. Running it in a thread keeps the async server free
        # to answer other requests meanwhile (ADR-003: no blocking calls in async code).
        vectors = await asyncio.to_thread(
            self._embedder.embed_documents, [chunk.content for chunk in chunks]
        )

        rows = [
            Chunk(
                document_id=document_id,
                chunk_index=index,
                content=chunk.content,
                page_number=chunk.page_number,
                embedding=vector,
            )
            for index, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True), start=start_index)
        ]
        self._session.add_all(rows)
        await self._session.flush()  # sends the INSERTs so the database fills in the ids
        return [row.id for row in rows]

    async def search(self, query: str, k: int = 5) -> list[SearchResult]:
        """Return the k chunks closest in meaning to the query, best first."""
        query_vector = await asyncio.to_thread(self._embedder.embed_query, query)

        # pgvector's cosine distance = 1 - cosine similarity, so the smallest distance is the best match.
        distance = Chunk.embedding.cosine_distance(query_vector)
        statement = (
            select(Chunk, Document, (1 - distance).label("score"))
            .join(Document, Chunk.document_id == Document.id)
            .order_by(distance)
            .limit(k)
        )
        rows = (await self._session.execute(statement)).all()

        return [
            SearchResult(
                chunk_id=chunk.id,
                content=chunk.content,
                page_number=chunk.page_number,
                filename=document.filename,
                company=document.company,
                fiscal_year=document.fiscal_year,
                score=float(score),
            )
            for chunk, document, score in rows
        ]
