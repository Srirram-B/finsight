# FinSight

An agentic AI research analyst that answers questions about company annual reports with page-level citations.
Built step by step with Spec-Driven Development: see `docs/specs`, `docs/adr` and `docs/devlog.md`.

## Run locally
1. Copy `.env.example` to `.env`
2. Start the database: `docker compose up -d`  (Postgres + pgvector on port 5433)
3. Install dependencies: `uv sync`
4. Create the tables: `uv run alembic upgrade head`
5. Run the tests: `uv run pytest -v`
6. See embeddings in action: `uv run python -m scripts.similarity_demo`
   Ask the librarian: `uv run python -m scripts.search_demo`
   Try the LLM gateway (needs Ollama): `uv run python -m scripts.llm_demo`
7. Start the API: `uv run uvicorn app.main:app --reload` and open http://localhost:8000/docs
8. Ask from the command line: `uv run python -m scripts.ask "What was the revenue growth?"`
9. Score FinSight on the golden set: `uv run python -m evals.run_evals --mode retrieval --label baseline`
