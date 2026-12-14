"""Acceptance tests for Component 5, the LLM gateway (spec 002, section 5).

Two kinds of tests:
  - FAKE model tests (T4, T5, T7, T8): a pretend server that answers exactly what we script,
    so we can test retries and errors on purpose. Fast, no Ollama needed.
  - REAL model tests (T1, T3, T6): talk to qwen2.5:7b in Ollama. Skipped if Ollama is not running.
"""

import json

import httpx
import pytest
from openai import AsyncOpenAI
from pydantic import BaseModel

from app.llm.client import LLMClient, LLMError, StructuredOutputError, get_llm_client


class Answer(BaseModel):
    answer: str
    pages: list[int]
    found: bool


QUESTION = [
    {"role": "system", "content": "Answer ONLY from the pages. Cite page numbers."},
    {"role": "user", "content": "Pages:\n[p.7] Attrition dropped to 12.5 percent.\n\nQuestion: What was attrition?"},
]


# ---------- the fake model ----------
def completion(text: str) -> dict:
    """What an OpenAI-compatible server returns for one answer."""
    return {
        "id": "fake", "object": "chat.completion", "created": 0, "model": "fake",
        "choices": [{"index": 0, "finish_reason": "stop",
                     "message": {"role": "assistant", "content": text}}],
        "usage": {"prompt_tokens": 50, "completion_tokens": 10, "total_tokens": 60},
    }


def fake_client(replies: list[str], tmp_path, fail: bool = False) -> LLMClient:
    """A gateway wired to a pretend server that gives the scripted replies in order."""
    queue = list(replies)

    def handler(request: httpx.Request) -> httpx.Response:
        if fail:
            raise httpx.ConnectError("connection refused")
        return httpx.Response(200, json=completion(queue.pop(0)))

    sdk = AsyncOpenAI(
        api_key="fake", base_url="http://fake/v1", max_retries=0,
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )
    return LLMClient(sdk, model="fake", log_path=str(tmp_path / "llm_calls.jsonl"))


def log_lines(tmp_path) -> list[dict]:
    path = tmp_path / "llm_calls.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


GOOD = '{"answer": "12.5%", "pages": [7], "found": true}'
BAD = '{"answer": 6, "pages": [4], "found": true}'  # the exact mistake qwen made in the benchmark


@pytest.mark.asyncio
async def test_t4_bad_json_then_good_succeeds_after_one_retry(tmp_path) -> None:
    llm = fake_client([BAD, GOOD], tmp_path)
    parsed, response = await llm.generate_structured(QUESTION, Answer)
    assert parsed.pages == [7] and parsed.found is True
    assert [line["kind"] for line in log_lines(tmp_path)] == ["structured", "structured_retry"]


@pytest.mark.asyncio
async def test_t5_bad_json_twice_raises(tmp_path) -> None:
    llm = fake_client([BAD, BAD], tmp_path)
    with pytest.raises(StructuredOutputError):
        await llm.generate_structured(QUESTION, Answer)


@pytest.mark.asyncio
async def test_t7_server_down_gives_a_clear_error(tmp_path) -> None:
    llm = fake_client([], tmp_path, fail=True)
    with pytest.raises(LLMError, match="Is Ollama running"):
        await llm.generate(QUESTION)
    assert log_lines(tmp_path)[0]["ok"] is False  # failures are logged too


@pytest.mark.asyncio
async def test_t8_every_call_writes_exactly_one_log_line(tmp_path) -> None:
    llm = fake_client(["first", "second"], tmp_path)
    await llm.generate(QUESTION)
    await llm.generate(QUESTION)
    lines = log_lines(tmp_path)
    assert len(lines) == 2
    assert lines[0]["input_tokens"] == 50 and lines[0]["output_tokens"] == 10


# ---------- the real model (qwen2.5:7b in Ollama) ----------
def ollama_running() -> bool:
    try:
        return httpx.get("http://localhost:11434/api/version", timeout=2).status_code == 200
    except httpx.HTTPError:
        return False


real = pytest.mark.skipif(not ollama_running(), reason="Ollama is not running")


@real
@pytest.mark.asyncio
async def test_t1_generate_returns_text_tokens_and_time() -> None:
    response = await get_llm_client().generate(QUESTION, max_tokens=50)
    assert response.text.strip()
    assert response.input_tokens > 0 and response.output_tokens > 0
    assert response.latency_s > 0
    assert "12.5" in response.text



@real
@pytest.mark.asyncio
async def test_t2_temperature_0_gives_the_same_answer_twice() -> None:
    first = await get_llm_client().generate(QUESTION, max_tokens=50)
    second = await get_llm_client().generate(QUESTION, max_tokens=50)
    assert first.text == second.text


@real
@pytest.mark.asyncio
async def test_t3_structured_output_from_the_real_model() -> None:
    parsed, _ = await get_llm_client().generate_structured(QUESTION, Answer)
    assert parsed.found is True
    assert 7 in parsed.pages


@real
@pytest.mark.asyncio
async def test_t6_stream_arrives_in_pieces() -> None:
    pieces = [piece async for piece in get_llm_client().stream(QUESTION)]
    assert len(pieces) > 1
    assert "12.5" in "".join(pieces)
