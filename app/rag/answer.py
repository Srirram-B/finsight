"""Answer service (spec 004, Component 11): question → retrieve → prompt → LLM → checked citations.

    search (Day 1) → build_messages (C10) → generate_structured (Day 2) → keep only real citations (D13, D15)
"""

import time

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.llm.client import LLMClient, get_llm_client
from app.rag.embeddings import Embedder, get_embedder
from app.rag.prompt import build_messages
from app.rag.vector_store import SearchResult, VectorStore

NOT_FOUND = "Not found in the uploaded documents."


class LLMAnswer(BaseModel):
    """The exact JSON shape the LLM must return."""

    answer: str
    sources: list[int]  # source numbers from the prompt, e.g. [1, 2]
    found: bool


class Citation(BaseModel):
    number: int  # the source number the LLM cited
    page: int  # filled in by OUR code from the search result, never written by the LLM
    filename: str
    company: str
    fiscal_year: str
    snippet: str  # start of the chunk, so a reader can see the evidence


class AskResult(BaseModel):
    question: str
    answer: str
    found: bool
    citations: list[Citation]
    seconds: float
    input_tokens: int
    output_tokens: int


def valid_source_numbers(cited: list[int], available: int) -> list[int]:
    """Keep only numbers that point to a real source (1..available), each once, in order."""
    kept: list[int] = []
    for number in cited:
        if 1 <= number <= available and number not in kept:
            kept.append(number)
    return kept


async def answer_from_results(question: str, results: list[SearchResult], llm: LLMClient) -> AskResult:
    """Everything after retrieval. Kept separate so it can be tested without a database."""
    start = time.perf_counter()

    if not results:  # nothing stored or nothing found: don't waste 20 s asking the LLM
        return AskResult(question=question, answer=NOT_FOUND, found=False, citations=[],
                         seconds=time.perf_counter() - start, input_tokens=0, output_tokens=0)

    parsed, response = await llm.generate_structured(build_messages(question, results), LLMAnswer)

    numbers = valid_source_numbers(parsed.sources, available=len(results))
    found = parsed.found and bool(numbers)  # D15: no valid proof → not found

    citations = [
        Citation(
            number=n,
            page=results[n - 1].page_number,
            filename=results[n - 1].filename,
            company=results[n - 1].company,
            fiscal_year=results[n - 1].fiscal_year,
            snippet=results[n - 1].content[:200],
        )
        for n in numbers
    ] if found else []

    return AskResult(
        question=question,
        answer=parsed.answer if found else NOT_FOUND,
        found=found,
        citations=citations,
        seconds=time.perf_counter() - start,
        input_tokens=response.input_tokens,
        output_tokens=response.output_tokens,
    )


async def answer_question(
    session: AsyncSession,
    question: str,
    k: int = 5,
    embedder: Embedder | None = None,
    llm: LLMClient | None = None,
) -> AskResult:
    """The full RAG loop: Retrieve the top-k chunks, Augment the prompt, Generate the answer."""
    start = time.perf_counter()
    results = await VectorStore(session, embedder or get_embedder()).search(question, k=k)
    result = await answer_from_results(question, results, llm or get_llm_client())
    return result.model_copy(update={"seconds": time.perf_counter() - start})
