"""Acceptance tests for Component 3 (spec 001: tests T1 and T2). Uses the real model, no database.

The first run downloads the model (~130 MB), so it can take a minute.
"""

import math

import pytest

from app.rag.embeddings import cosine_similarity, get_embedder


@pytest.fixture(scope="module")
def embedder():
    return get_embedder()


def test_t1_vector_has_384_numbers_and_length_1(embedder) -> None:
    vector = embedder.embed_query("What was TCS's revenue in FY24?")
    assert len(vector) == 384
    assert embedder.dimension == 384
    length = math.sqrt(sum(x * x for x in vector))
    assert abs(length - 1.0) < 0.001


def test_t2_similar_meanings_score_higher(embedder) -> None:
    revenue, sales, cat = embedder.embed_documents(
        ["Revenue grew 12% this year", "Sales increased compared to last year", "The cat sat on the mat"]
    )
    sim_revenue_sales = cosine_similarity(revenue, sales)
    sim_revenue_cat = cosine_similarity(revenue, cat)
    assert sim_revenue_sales > sim_revenue_cat + 0.2


def test_one_vector_per_text_and_empty_input(embedder) -> None:
    assert len(embedder.embed_documents(["a", "b", "c"])) == 3
    assert embedder.embed_documents([]) == []
