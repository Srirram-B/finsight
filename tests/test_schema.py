"""Acceptance tests for Component 2 (spec 001: data model and test T4).

Needs the database running and migrated:  docker compose up -d  then  uv run alembic upgrade head
"""

import random

import pytest
from sqlalchemy import func, select, text

from app.db.models import EMBEDDING_DIM, Chunk, Document
from app.db.session import SessionLocal


def fake_vector() -> list[float]:
    """A random 384-number vector. Real embeddings arrive in Component 3."""
    return [random.uniform(-1, 1) for _ in range(EMBEDDING_DIM)]


@pytest.mark.asyncio
async def test_tables_and_vector_column_exist() -> None:
    async with SessionLocal() as session:
        column_type = await session.scalar(
            text(
                "SELECT format_type(atttypid, atttypmod) FROM pg_attribute "
                "WHERE attrelid = 'chunks'::regclass AND attname = 'embedding'"
            )
        )
    assert column_type == "vector(384)"


@pytest.mark.asyncio
async def test_deleting_a_document_deletes_its_chunks() -> None:  # spec 001, T4
    async with SessionLocal() as session:
        doc = Document(filename="test.pdf", company="TEST", fiscal_year="FY24")
        doc.chunks = [
            Chunk(chunk_index=i, content=f"chunk {i}", page_number=1, embedding=fake_vector())
            for i in range(3)
        ]
        session.add(doc)
        await session.commit()
        doc_id = doc.id

        count = select(func.count()).select_from(Chunk).where(Chunk.document_id == doc_id)
        assert await session.scalar(count) == 3

        await session.delete(doc)
        await session.commit()
        assert await session.scalar(count) == 0


@pytest.mark.asyncio
async def test_wrong_vector_size_is_rejected() -> None:
    """The database itself refuses a vector that is not 384 numbers long."""
    async with SessionLocal() as session:
        doc = Document(filename="bad.pdf", company="TEST", fiscal_year="FY24")
        doc.chunks = [Chunk(chunk_index=0, content="x", page_number=1, embedding=[0.1, 0.2, 0.3])]
        session.add(doc)
        with pytest.raises(Exception):
            await session.commit()
        await session.rollback()
