"""Acceptance tests for Component 12, the API (spec 004). Needs the database running.

The LLM is replaced by the fake one using FastAPI's dependency_overrides:
"whenever an endpoint asks for get_llm_client, give it this fake instead".
Note: these empty the documents and chunks tables first — in the TEST database (conftest.py).
"""

import pymupdf
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from app.db.session import SessionLocal
from app.llm.client import get_llm_client
from app.main import app
from tests.test_llm import fake_client


@pytest_asyncio.fixture(autouse=True)
async def empty_tables():
    async with SessionLocal() as session:
        await session.execute(text("TRUNCATE documents CASCADE"))
        await session.commit()
    yield
    app.dependency_overrides.clear()  # never leak a fake into the next test


def tiny_pdf_bytes() -> bytes:
    document = pymupdf.open()
    for fact in ["Revenue grew 4.6% in FY 2026.", "The board declared a dividend of 28 rupees per share."]:
        document.new_page().insert_text((72, 72), fact)
    data = document.tobytes()
    document.close()
    return data


def client() -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test", timeout=120)


async def upload(api: AsyncClient):
    return await api.post(
        "/documents",
        files={"file": ("tiny_report.pdf", tiny_pdf_bytes(), "application/pdf")},
        data={"company": "TEST", "fiscal_year": "FY26"},
    )


@pytest.mark.asyncio
async def test_upload_a_pdf() -> None:
    async with client() as api:
        response = await upload(api)
    assert response.status_code == 200
    assert response.json()["pages"] == 2 and response.json()["chunks"] == 2


@pytest.mark.asyncio
async def test_upload_a_non_pdf_is_rejected() -> None:
    async with client() as api:
        response = await api.post(
            "/documents",
            files={"file": ("notes.txt", b"hello", "text/plain")},
            data={"company": "TEST", "fiscal_year": "FY26"},
        )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_ask_returns_an_answer_with_real_page_numbers(tmp_path) -> None:
    app.dependency_overrides[get_llm_client] = lambda: fake_client(
        ['{"answer": "A dividend of 28 rupees per share [1].", "sources": [1], "found": true}'], tmp_path
    )
    async with client() as api:
        await upload(api)
        response = await api.post("/ask", json={"question": "What dividend was declared?", "k": 1})

    assert response.status_code == 200
    body = response.json()
    assert body["found"] is True
    assert body["citations"][0]["page"] == 2  # the dividend is on page 2 of the tiny PDF
    assert body["citations"][0]["filename"] == "tiny_report.pdf"


@pytest.mark.asyncio
async def test_ask_when_the_llm_is_down_gives_503(tmp_path) -> None:
    app.dependency_overrides[get_llm_client] = lambda: fake_client([], tmp_path, fail=True)
    async with client() as api:
        await upload(api)
        response = await api.post("/ask", json={"question": "What dividend was declared?"})
    assert response.status_code == 503
    assert "Is Ollama running" in response.json()["detail"]


@pytest.mark.asyncio
async def test_a_too_short_question_is_rejected_with_422() -> None:
    async with client() as api:
        response = await api.post("/ask", json={"question": "Hi"})
    assert response.status_code == 422
