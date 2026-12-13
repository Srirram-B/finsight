"""Acceptance tests for Component 4 (spec 001: tests T3 and T5). Needs the database running and migrated.

Note: these tests empty the documents and chunks tables before each test.
Later we will give tests their own database so they never touch development data.
"""

import pytest
import pytest_asyncio
from sqlalchemy import text

from app.db.models import Document
from app.db.session import SessionLocal
from app.rag.embeddings import get_embedder
from app.rag.vector_store import ChunkInput, VectorStore
from scripts.sample_data import SENTENCES


@pytest_asyncio.fixture(autouse=True)
async def empty_tables():
    async with SessionLocal() as session:
        await session.execute(text("TRUNCATE documents CASCADE"))
        await session.commit()


async def store_sentences(session) -> VectorStore:
    store = VectorStore(session, get_embedder())
    document = Document(filename="tcs_fy24.pdf", company="TCS", fiscal_year="FY24")
    session.add(document)
    await session.flush()
    chunks = [ChunkInput(content=s, page_number=page) for page, s in enumerate(SENTENCES, start=1)]
    ids = await store.add_chunks(document.id, chunks)
    await session.commit()
    assert len(ids) == len(SENTENCES)
    return store


@pytest.mark.asyncio
async def test_t3_search_finds_revenue_for_a_sales_question() -> None:
    async with SessionLocal() as session:
        store = await store_sentences(session)
        results = await store.search("How did sales change?", k=3)

    assert len(results) == 3
    assert "Revenue grew 12% this year" in [r.content for r in results]


@pytest.mark.asyncio
async def test_results_carry_citation_and_are_sorted_by_score() -> None:
    async with SessionLocal() as session:
        store = await store_sentences(session)
        results = await store.search("What dividend was paid to shareholders?", k=5)

    top = results[0]
    assert top.content == "The board declared a dividend of 28 rupees per share"
    assert top.filename == "tcs_fy24.pdf" and top.page_number == 3  # what a citation needs
    scores = [r.score for r in results]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= s <= 1 for s in scores)


@pytest.mark.asyncio
async def test_t5_search_on_empty_database_returns_empty_list() -> None:
    async with SessionLocal() as session:
        results = await VectorStore(session, get_embedder()).search("anything", k=5)
    assert results == []
