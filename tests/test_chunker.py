"""Acceptance tests for Component 8, the chunker (spec 003: T4–T7).

Most tests count "tokens" as words, so the numbers are easy to check by eye.
The last test uses the real bge tokenizer.
"""

import pytest

from app.ingest.chunker import chunk_pages, split_sentences
from app.ingest.pdf_parser import Page


def words(text: str) -> int:
    """A simple stand-in token counter: 1 word = 1 token."""
    return len(text.split())


# 10 sentences of 6 words each = 60 "tokens" on one page
PAGE_TEXT = " ".join(f"Sentence number {i} talks about revenue." for i in range(1, 11))
TWO_PAGES = [Page(number=4, text=PAGE_TEXT), Page(number=5, text="Attrition dropped to 12.5 percent. Headcount rose.")]


def test_sentences_are_split_correctly() -> None:
    text = "Revenue grew 12.5% this year. Margin fell! Why? ₹28 dividend was paid."
    assert split_sentences(text) == ["Revenue grew 12.5% this year.", "Margin fell!", "Why?", "₹28 dividend was paid."]


def test_t4_no_chunk_is_longer_than_max_tokens() -> None:
    chunks = chunk_pages(TWO_PAGES, max_tokens=20, overlap_tokens=6, count_tokens=words)
    assert len(chunks) > 1
    assert all(words(chunk.content) <= 20 for chunk in chunks)


# TODO (Sriram's hands-on task): write test_t5_no_chunk_mixes_two_pages here.
def test_t5_no_chunk_mixes_two_pages() -> None:
    chunks = chunk_pages(TWO_PAGES, max_tokens=20, overlap_tokens=6, count_tokens=words)
    for chunk in chunks:
        if chunk.page_number == 5:
            assert "revenue" not in chunk.content

def test_t6_no_sentence_is_lost() -> None:
    chunks = chunk_pages(TWO_PAGES, max_tokens=20, overlap_tokens=6, count_tokens=words)
    all_text = " ".join(chunk.content for chunk in chunks)
    for page in TWO_PAGES:
        for sentence in split_sentences(page.text):
            assert sentence in all_text


def test_t7_consecutive_chunks_overlap() -> None:
    chunks = chunk_pages(TWO_PAGES[:1], max_tokens=20, overlap_tokens=6, count_tokens=words)
    first, second = chunks[0].content, chunks[1].content
    last_sentence_of_first = split_sentences(first)[-1]
    assert second.startswith(last_sentence_of_first)  # the edge sentence appears in both


def test_a_huge_sentence_is_split_by_words() -> None:
    flat_table = "Revenue " + " ".join(str(n) for n in range(50))  # one 51-word "sentence", no full stops
    chunks = chunk_pages([Page(number=1, text=flat_table)], max_tokens=20, overlap_tokens=5, count_tokens=words)
    assert len(chunks) == 3
    assert all(words(chunk.content) <= 20 for chunk in chunks)


def test_with_the_real_bge_tokenizer() -> None:
    long_text = " ".join(f"Revenue from operations grew {n}% to 2,40,893 crore in FY{n}." for n in range(60))
    chunks = chunk_pages([Page(number=9, text=long_text)])  # defaults: 300 tokens, 50 overlap, bge counter

    from app.ingest.chunker import get_token_counter

    count = get_token_counter()
    assert len(chunks) > 1
    assert all(count(chunk.content) <= 300 for chunk in chunks)
    assert all(chunk.page_number == 9 for chunk in chunks)


@pytest.mark.parametrize("text", ["", "   "])
def test_empty_text_gives_no_chunks(text: str) -> None:
    assert chunk_pages([Page(number=1, text=text)], count_tokens=words) == []
