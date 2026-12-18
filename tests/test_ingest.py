"""Acceptance tests for Component 9, ingestion (spec 003: T8, T9). Needs the database running.

Note: these empty the documents and chunks tables first — in the TEST database (conftest.py).
"""

import pymupdf
import pytest
import pytest_asyncio
from sqlalchemy import func, select, text

from app.db.models import Chunk, Document
from app.db.session import SessionLocal
from app.ingest.service import ingest_pdf
from app.rag.embeddings import get_embedder
from app.rag.vector_store import VectorStore

FACTS = [
    "Revenue from operations grew 12% this year.",
    "",  # an empty page
    "Attrition dropped to 12.5 percent. Headcount rose to 6,00,000 employees.",
    "The board declared a final dividend of 28 rupees per share.",
]


@pytest_asyncio.fixture(autouse=True)
async def empty_tables():
    async with SessionLocal() as session:
        await session.execute(text("TRUNCATE documents CASCADE"))
        await session.commit()


@pytest.fixture
def report_pdf(tmp_path):
    path = tmp_path / "tiny_report.pdf"
    document = pymupdf.open()
    for fact in FACTS:
        page = document.new_page()
        if fact:
            page.insert_text((72, 72), fact)
    document.save(path)
    document.close()
    return path


async def count(model) -> int:
    async with SessionLocal() as session:
        return await session.scalar(select(func.count()).select_from(model))


@pytest.mark.asyncio
async def test_t8_ingest_then_search_finds_the_fact_on_the_right_page(report_pdf) -> None:
    async with SessionLocal() as session:
        report = await ingest_pdf(session, report_pdf, company="TEST", fiscal_year="FY26")

    assert report.pages == 3  # 4 pages, one of them empty
    assert report.chunks == 3
    assert await count(Document) == 1 and await count(Chunk) == 3

    async with SessionLocal() as session:
        results = await VectorStore(session, get_embedder()).search("What dividend was paid per share?", k=1)
    assert results[0].page_number == 4
    assert results[0].company == "TEST" and results[0].fiscal_year == "FY26"


@pytest.mark.asyncio
async def test_t9_loading_the_same_file_twice_replaces_it(report_pdf) -> None:
    for _ in range(2):
        async with SessionLocal() as session:
            await ingest_pdf(session, report_pdf, company="TEST", fiscal_year="FY26")

    assert await count(Document) == 1
    assert await count(Chunk) == 3


@pytest.mark.asyncio
async def test_a_failure_halfway_leaves_nothing_behind(report_pdf) -> None:
    class BrokenEmbedder:
        dimension = 384

        def embed_documents(self, texts):
            raise RuntimeError("model crashed")

        def embed_query(self, text):
            raise RuntimeError("model crashed")

    async with SessionLocal() as session:
        with pytest.raises(RuntimeError):
            await ingest_pdf(session, report_pdf, "TEST", "FY26", embedder=BrokenEmbedder())

    assert await count(Document) == 0  # the rollback removed the half-made document
    assert await count(Chunk) == 0
