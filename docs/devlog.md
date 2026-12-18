# Dev log

## 2026-12-09 / 10 — Day 1
- Learned: embeddings, vectors vs chunks vs dimensions, cosine similarity, HNSW, why pgvector, where embeddings fail (exact terms → hybrid search later).
- Wrote: project spec 000, vector-storage spec 001, ADRs 001–004.
- Built: Component 1 — Docker Compose (Postgres 16 + pgvector), settings, async DB session, `/health` endpoint, acceptance test.
- Open: ADR-005 LLM choice — benchmark Ollama 3B vs 8B on the laptop before Day 2.

## 2026-12-11 / 12 — Day 1 (continued)
- Component 1 passed on the laptop after a fix: a Windows Postgres was already using port 5432, so the app logged in to the wrong database (503 "unreachable"). Moved the Docker database to port 5433.
- Learned: image vs container, ports, how a health check catches configuration problems.
- Built: Component 2 — SQLAlchemy models `documents` and `chunks` (vector(384) + HNSW cosine index), Alembic migration 0001, schema tests (vector column, cascade delete T4, wrong vector size rejected).
- Component 2 passed on the laptop (4 tests); tried migration downgrade and upgrade.

## 2026-12-12 — Day 1 (continued)
- Built: Component 3 — `Embedder` interface and `BgeEmbedder` (sentence-transformers, CPU, normalised vectors, query prefix only on questions), `get_embedder()` loads the model once. Tests T1 (384 numbers, length 1) and T2 (similar meanings score higher). Demo script `scripts/similarity_demo.py`.
- Component 3 passed on the laptop (7 tests). Demo, "How did sales change?": Sales increased 0.73 · Revenue grew 0.59 · Operating margin fell 0.58 · Dividend 0.42 · Cat 0.32. Same order with and without the query prefix.
- Learned: scores are relative, not absolute (even "cat" scores 0.32), so a "not found" cut-off must be calibrated on real data; embeddings rank by topic, so "margin fell" sits close to "revenue grew" (motivates reranking in Week 2).
- Built: Component 4 — `VectorStore.add_chunks` (embeds in a thread, inserts rows, caller commits) and `VectorStore.search` (pgvector `<=>` cosine distance, joins documents for citations, returns score = 1 − distance, best first). Tests T3 (sales question finds revenue in top 3), citation + sorted scores, T5 (empty database → empty list). Demo `scripts/search_demo.py`.
- TODO: give tests their own database (they currently empty the dev tables).

## 2026-12-13 / 14 — Day 2
- Wrap-up of Day 1: project moved to C:\Users\sriram\projects\finsight, first commit, pushed to GitHub.
- Learned: tokens, context window, system/user/assistant messages, temperature, streaming, structured output, hallucination, model size.
- Benchmark (scripts/llm_benchmark.py): llama3.2:3b fast but broke rules; qwen2.5:7b slower but reliable → ADR-005.
- First hands-on code change: stricter "not found" check in the benchmark (found=false must cite no pages) — dropped llama3.2:3b from 10/10 to 5/10.
- Built: Component 5 — LLM gateway (generate, stream, generate_structured with one retry), usage log in logs/llm_calls.jsonl, spec 002, ADR-005, ADR-006, tests T1–T8 (fake-model tests for retries and errors).

## 2026-12-15 / 16 / 17 — Day 3
- Built: Component 7 (PDF reader, PyMuPDF, ADR-007), Component 8 (sentence-aware chunker, bge tokenizer, overlap, never crosses a page), Component 9 (ingestion in one transaction, batches of 128, re-ingest replaces; scripts ingest / ask_report / inspect_pdf / chunk_preview).
- My code: Unicode NFKC fix for ligatures ("proﬁt" → "profit") found in the real report; test T5 (no chunk mixes two pages).
- Real report: TCS Integrated Annual Report FY26 loaded. "What was the revenue growth?" → p.58 first: "revenue grew 4.6% in FY 2026, compared to 6.0%". Found: printed page 99 = PDF page 69 (30-page offset), headers glued into chunks, ₹ read as "H" on some pages, tables flattened.

## 2026-12-17 — Day 4
- Wrote FinSight's system prompt (7 rules) myself.
- Built: Component 10 (prompt builder: numbered sources inside <sources>), Component 11 (answer service: citations checked by code, made-up source numbers removed, no proof → "Not found"), Component 12 (API: POST /ask, POST /documents; 503 when the LLM is down, 400 for non-PDFs, 422 for bad input), spec 004.

## 2026-12-17 — Day 5
- Golden set: 32 questions (26 answerable, 6 not in the report) built from the real TCS FY26 PDF; expected pages found by searching the extracted text.
- Built: evals/metrics.py, evals/run_evals.py (retrieval and full modes, reports saved), tests/conftest.py (separate test database), spec 005.
- My code: citation_precision (test-first: the tests were written before the function).
