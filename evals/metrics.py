"""Scoring rules for one question (D19: exact checks only, no AI judge).

Each function takes plain lists and strings, so each can be tested on its own.
"""


def hit_at_k(retrieved_pages: list[int], expected_pages: list[int]) -> bool:
    """Retrieval: was ANY expected page among the retrieved chunks?"""
    return any(page in expected_pages for page in retrieved_pages)


def reciprocal_rank(retrieved_pages: list[int], expected_pages: list[int]) -> float:
    """Retrieval: 1 if the first chunk is from an expected page, 1/2 if the second is, ... 0 if none.
    The average of this over all questions is called MRR (mean reciprocal rank)."""
    for rank, page in enumerate(retrieved_pages, start=1):
        if page in expected_pages:
            return 1 / rank
    return 0.0


def answer_contains_facts(answer: str, must_include: list[str]) -> bool:
    """Answer: does it contain every key fact (e.g. "4.6%")? Case does not matter."""
    plain_answer = answer.lower().replace(",", "")
    return all(fact.lower().replace(",", "") in plain_answer for fact in must_include)


def citation_precision(cited_pages: list[int], expected_pages: list[int]) -> float | None:
    """...the docstring stays as it is..."""
    if not cited_pages:              # 4 spaces: inside the function
        return None                  # 8 spaces: inside the "if"
    else:                            # 4 spaces: same level as "if"
        count = 0                    # 8 spaces: inside the "else"
        for page in cited_pages:     # 8 spaces
            if page in expected_pages:   # 12 spaces: inside the "for"
                count = count + 1        # 16 spaces: inside this "if"
        return count / len(cited_pages)  # 8 spaces: back inside "else", after the loop
