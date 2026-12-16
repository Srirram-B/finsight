"""Ask FinSight a question and get a written answer with citations (full RAG loop):

    uv run python -m scripts.ask "What was the revenue growth?"
"""

import argparse
import asyncio

from app.db.session import SessionLocal
from app.rag.answer import answer_question


async def main() -> None:
    parser = argparse.ArgumentParser(description="Ask FinSight a question.")
    parser.add_argument("question")
    parser.add_argument("--k", type=int, default=5, help="how many chunks to give the LLM (default 5)")
    args = parser.parse_args()

    print(f'Q: "{args.question}"\nThinking (about 20–30 s on CPU) ...\n')
    async with SessionLocal() as session:
        result = await answer_question(session, args.question, k=args.k)

    print(f"A: {result.answer}\n")
    for c in result.citations:
        print(f"  [{c.number}] {c.company} {c.fiscal_year}, {c.filename}, p.{c.page}")
        print(f"      \"{c.snippet[:150]}...\"")
    print(f"\n({result.seconds:.1f} s, tokens in/out: {result.input_tokens}/{result.output_tokens})")


if __name__ == "__main__":
    asyncio.run(main())
