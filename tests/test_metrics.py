"""Tests for the scoring rules in evals/metrics.py.

The citation_precision tests fail until Sriram writes that function (test-first: red, then green).
"""

from evals.metrics import answer_contains_facts, citation_precision, hit_at_k, reciprocal_rank


def test_hit_at_k() -> None:
    assert hit_at_k([344, 58, 226], expected_pages=[8, 58]) is True
    assert hit_at_k([344, 226], expected_pages=[8, 58]) is False


def test_reciprocal_rank() -> None:
    assert reciprocal_rank([58, 344], expected_pages=[58]) == 1.0  # right page first
    assert reciprocal_rank([344, 226, 58], expected_pages=[58]) == 1 / 3  # third
    assert reciprocal_rank([344, 226], expected_pages=[58]) == 0.0  # not retrieved


def test_answer_contains_facts() -> None:
    assert answer_contains_facts("Revenue grew 4.6% in FY 2026 [1].", ["4.6%"]) is True
    assert answer_contains_facts("Revenue grew about 5%.", ["4.6%"]) is False
    assert answer_contains_facts("The CEO is K KRITHIVASAN.", ["Krithivasan"]) is True


def test_answer_contains_facts_ignores_comma_style() -> None:
    # Indian commas (2,67,021) and international commas (267,021) are the same number.
    assert answer_contains_facts("Revenue was ₹2,67,021 crore.", ["267,021"]) is True
    assert answer_contains_facts("Revenue was ₹267,021 crore.", ["2,67,021"]) is True
    assert answer_contains_facts("Revenue was ₹2,67,000 crore.", ["267,021"]) is False


def test_citation_precision_all_right() -> None:
    assert citation_precision([58, 8], expected_pages=[8, 58]) == 1.0


def test_citation_precision_half_right() -> None:
    assert citation_precision([58, 344], expected_pages=[8, 58]) == 0.5


def test_citation_precision_the_tata_sons_case() -> None:
    assert citation_precision([344, 226, 78, 104, 335], expected_pages=[8]) == 0.0


def test_citation_precision_nothing_cited() -> None:
    assert citation_precision([], expected_pages=[8]) is None
