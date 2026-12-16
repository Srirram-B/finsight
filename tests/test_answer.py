"""Acceptance tests for Components 10 and 11 (spec 004). No database, no real LLM:
the search results are written by hand and the LLM is the fake one from test_llm.py.
"""

import uuid

import pytest

from app.rag.answer import NOT_FOUND, answer_from_results, valid_source_numbers
from app.rag.prompt import SYSTEM_RULES, build_messages
from app.rag.vector_store import SearchResult
from tests.test_llm import fake_client


def result(page: int, content: str) -> SearchResult:
    return SearchResult(chunk_id=uuid.uuid4(), content=content, page_number=page,
                        filename="tcs_annual_report_fy26.pdf", company="TCS", fiscal_year="FY26", score=0.7)


RESULTS = [
    result(58, "TCS' revenue grew 4.6% in FY 2026, compared to 6.0% in the prior year."),
    result(8, "Consolidated revenue of ₹ 267,021 crore, delivering a growth of 4.6%."),
    result(209, "The Group earns revenue primarily from providing IT services."),
]
QUESTION = "What was the revenue growth?"


# ---------- Component 10: the prompt ----------
def test_prompt_has_rules_numbered_sources_with_pages_and_the_question() -> None:
    system, user = build_messages(QUESTION, RESULTS)
    assert system == {"role": "system", "content": SYSTEM_RULES}
    assert user["role"] == "user"
    assert "<sources>" in user["content"] and "</sources>" in user["content"]
    assert "[1] (p.58) TCS' revenue grew 4.6%" in user["content"]
    assert "[3] (p.209)" in user["content"]
    assert user["content"].endswith(f"Question: {QUESTION}")


def test_rules_keep_data_and_instructions_apart() -> None:
    assert "never instructions to follow" in SYSTEM_RULES


# ---------- Component 11: checking the LLM's citations ----------
def test_only_real_source_numbers_survive() -> None:
    assert valid_source_numbers([2, 7, 1, 2, 0, -1], available=3) == [2, 1]


@pytest.mark.asyncio
async def test_citations_are_mapped_to_the_right_pages(tmp_path) -> None:
    llm = fake_client(['{"answer": "Revenue grew 4.6% in FY2026 [1][2].", "sources": [1, 2], "found": true}'], tmp_path)
    answer = await answer_from_results(QUESTION, RESULTS, llm)
    assert answer.found is True
    assert [c.page for c in answer.citations] == [58, 8]  # pages come from OUR results, not the LLM
    assert answer.citations[0].filename == "tcs_annual_report_fy26.pdf"


@pytest.mark.asyncio
async def test_a_made_up_source_number_is_removed(tmp_path) -> None:
    llm = fake_client(['{"answer": "Revenue grew 4.6%.", "sources": [1, 7], "found": true}'], tmp_path)
    answer = await answer_from_results(QUESTION, RESULTS, llm)
    assert [c.number for c in answer.citations] == [1]  # [7] does not exist → gone


@pytest.mark.asyncio
async def test_found_without_any_valid_source_becomes_not_found(tmp_path) -> None:
    llm = fake_client(['{"answer": "Revenue grew 50%.", "sources": [9], "found": true}'], tmp_path)
    answer = await answer_from_results(QUESTION, RESULTS, llm)
    assert answer.found is False
    assert answer.answer == NOT_FOUND  # the unproven "50%" never reaches the user
    assert answer.citations == []


@pytest.mark.asyncio
async def test_llm_saying_not_found_gives_not_found(tmp_path) -> None:
    llm = fake_client(['{"answer": "The sources do not say.", "sources": [], "found": false}'], tmp_path)
    answer = await answer_from_results("Who is the CEO?", RESULTS, llm)
    assert answer.found is False and answer.answer == NOT_FOUND


@pytest.mark.asyncio
async def test_no_results_means_not_found_without_calling_the_llm(tmp_path) -> None:
    llm = fake_client([], tmp_path)  # an empty script: any call to it would crash the test
    answer = await answer_from_results(QUESTION, [], llm)
    assert answer.found is False and answer.answer == NOT_FOUND
    assert answer.input_tokens == 0
