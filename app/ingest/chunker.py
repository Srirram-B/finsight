"""Chunker (spec 003, Component 8): cut pages into chunks the embedding model can read well.

Rules (D10):
  - whole sentences only (a sentence longer than the limit is split by words, rarely needed)
  - at most `max_tokens` per chunk, counted with the embedding model's own tokenizer
  - each new chunk starts by repeating the last sentences (up to `overlap_tokens`) of the previous one
  - chunks never cross a page boundary, so every chunk has exactly one page number
"""

import re
from collections.abc import Callable
from functools import lru_cache

from app.core.config import get_settings
from app.ingest.pdf_parser import Page
from app.rag.vector_store import ChunkInput

TokenCounter = Callable[[str], int]

# A sentence ends with . ! or ? followed by a space and a capital letter, digit, quote or bracket.
# "12.5 percent" is not split (no space after the dot). Known limit: "Rs. 28" is split.
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"“(₹])")


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE_END.split(text) if s.strip()]


@lru_cache
def get_token_counter() -> TokenCounter:
    """Count tokens exactly as the embedding model (bge) will see them."""
    from transformers import AutoTokenizer  # installed with sentence-transformers

    tokenizer = AutoTokenizer.from_pretrained(get_settings().embedding_model)
    return lambda text: len(tokenizer.encode(text, add_special_tokens=False))


def _split_long_sentence(sentence: str, max_tokens: int, count: TokenCounter) -> list[str]:
    """Rare case: one sentence is longer than a whole chunk (e.g. a flattened table). Split it by words."""
    parts: list[str] = []
    current: list[str] = []
    for word in sentence.split():
        if current and count(" ".join([*current, word])) > max_tokens:
            parts.append(" ".join(current))
            current = []
        current.append(word)
    if current:
        parts.append(" ".join(current))
    return parts


def _overlap_tail(sentences: list[str], overlap_tokens: int, count: TokenCounter) -> list[str]:
    """The last whole sentences of a chunk that together fit within `overlap_tokens`."""
    tail: list[str] = []
    for sentence in reversed(sentences):
        if count(" ".join([sentence, *tail])) > overlap_tokens:
            break
        tail.insert(0, sentence)
    return tail


def chunk_page(page: Page, max_tokens: int, overlap_tokens: int, count: TokenCounter) -> list[ChunkInput]:
    sentences: list[str] = []
    for sentence in split_sentences(page.text):
        if count(sentence) > max_tokens:
            sentences.extend(_split_long_sentence(sentence, max_tokens, count))
        else:
            sentences.append(sentence)

    chunks: list[ChunkInput] = []
    current: list[str] = []
    for sentence in sentences:
        if current and count(" ".join([*current, sentence])) > max_tokens:
            chunks.append(ChunkInput(content=" ".join(current), page_number=page.number))
            current = _overlap_tail(current, overlap_tokens, count)
            if current and count(" ".join([*current, sentence])) > max_tokens:
                current = []  # overlap + next sentence would not fit: start clean
        current.append(sentence)
    if current:
        chunks.append(ChunkInput(content=" ".join(current), page_number=page.number))
    return chunks


def chunk_pages(
    pages: list[Page],
    max_tokens: int = 300,
    overlap_tokens: int = 50,
    count_tokens: TokenCounter | None = None,
) -> list[ChunkInput]:
    """Chunk every page separately (chunks never cross pages) and return them in reading order."""
    count = count_tokens or get_token_counter()
    return [chunk for page in pages for chunk in chunk_page(page, max_tokens, overlap_tokens, count)]
