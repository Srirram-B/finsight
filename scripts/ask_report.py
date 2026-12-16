"""Search the loaded reports (retrieval only, no LLM yet):

    uv run python -m scripts.ask_report "What was the revenue growth?"
    uv run python -m scripts.ask_report "How many employees?" --k 3
"""

import argparse
import asyncio

from app.db.session import SessionLocal
from app.rag.embeddings import get_embedder
from app.rag.vector_store import VectorStore


async def main() -> None:
    parser = argparse.ArgumentParser(description="Search the loaded reports.")
    parser.add_argument("question")
    parser.add_argument("--k", type=int, default=5, help="how many results (default 5)")
    args = parser.parse_args()

    async with SessionLocal() as session:
        results = await VectorStore(session, get_embedder()).search(args.question, k=args.k)

    if not results:
        print("No chunks stored yet. Load a report first with scripts.ingest.")
        return
    print(f'Q: "{args.question}"\n')
    for rank, r in enumerate(results, start=1):
        print(f"#{rank}  score {r.score:.3f}   [{r.company} {r.fiscal_year}, {r.filename}, p.{r.page_number}]")
        print(f"    {r.content[:400]}{' ...' if len(r.content) > 400 else ''}\n")


if __name__ == "__main__":
    asyncio.run(main())
