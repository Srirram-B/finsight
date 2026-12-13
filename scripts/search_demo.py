"""Ask the librarian: run  uv run python -m scripts.search_demo

Stores 10 sample sentences as a fake TCS report, asks a few questions,
prints the top 3 answers with their citation and score, then deletes the sample report.
Edit QUESTIONS and run it again to experiment.
"""

import asyncio

from app.db.models import Document
from app.db.session import SessionLocal
from app.rag.embeddings import get_embedder
from app.rag.vector_store import ChunkInput, VectorStore
from scripts.sample_data import SENTENCES

QUESTIONS = [
    "How did sales change?",
    "How many people work at the company?",
    "Did employees leave the company?",
    "How much money does the company have?",
]


async def main() -> None:
    async with SessionLocal() as session:
        store = VectorStore(session, get_embedder())

        document = Document(filename="demo_tcs_fy24.pdf", company="TCS", fiscal_year="FY24")
        session.add(document)
        await session.flush()
        await store.add_chunks(
            document.id, [ChunkInput(s, page) for page, s in enumerate(SENTENCES, start=1)]
        )
        await session.commit()

        for question in QUESTIONS:
            print(f'\nQ: "{question}"')
            for result in await store.search(question, k=3):
                print(f"  {result.score:.3f}  {result.content}   [{result.filename}, p.{result.page_number}]")

        await session.delete(document)  # its chunks go too (ON DELETE CASCADE)
        await session.commit()


if __name__ == "__main__":
    asyncio.run(main())
