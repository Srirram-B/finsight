# 000 — FinSight Project Spec
Status: Approved · Version 1.0 · 2026-12-10

## 1. Problem
Analysts and investors spend hours reading 200-page annual reports to answer
simple questions ("how did TCS's margin change over 3 years and why?").
Generic chatbots answer from memory, invent numbers and give no sources.

## 2. Users
- Equity research analysts and retail investors comparing listed Indian companies.
- They want fast, trustworthy answers from annual reports without reading them manually.
- They need to verify every number, so each answer must point to its source page.

## 3. Goals (v1 must)
- G1. Ingest: a user uploads an annual report PDF; it is parsed, chunked, embedded
  and searchable within 5 minutes.
- G2. Ask: a user asks a question in plain English and gets an answer grounded
  only in the uploaded reports.
- G3. Cite: every factual claim cites document name + page number.
- G4. Admit gaps: if the reports do not contain the answer, the system says
  "Not found in the uploaded documents" instead of guessing.
- G5. Research briefs: for multi-step questions, agents plan, research, calculate
  and write a brief; a critic checks numbers against sources; the user approves
  the plan before it runs.
- G6. Measure: an evaluation script scores retrieval and answer quality on a
  golden question set.

## 4. Non-goals (not in v1)
- Next.js frontend (a Streamlit demo page only).
- Multi-user workspaces and access control.
- Running arbitrary Python code (calculator and SQL tools only).
- Highlighting passages inside the PDF (page-level citations only).
- Live stock prices, news or web search.
- Investment advice or buy/sell recommendations.

## 5. Components
- Ingestion pipeline: parse PDF (text + tables) → chunk → embed → store.
- Retrieval: hybrid search (vector + keyword), reranking, citations.
- LLM module: one interface for all model calls; structured output; cost logging.
- Agents: LangGraph graph of Planner, Researcher, Analyst, Writer, Critic.
- Backend API: FastAPI endpoints for upload, ask, runs, approval; SSE streaming.
- Storage: PostgreSQL + pgvector for documents, chunks, vectors, figures, checkpoints.
- Evals and tracing: golden-set evaluation script; Langfuse traces.
- Demo UI: Streamlit page.

## 6. Success metrics (v1 targets, revised after the baseline)
- Retrieval recall@5 ≥ 0.80 on 30 golden questions.
- Answer faithfulness ≥ 0.85 (claims supported by retrieved text).
- Citation accuracy ≥ 90% (cited page really contains the claim).
- "Not found" correctly returned for ≥ 4 of 5 unanswerable golden questions.
- Simple question answered in < 10 s; agent brief in < 2 min.
- Running cost: ₹0 (free models and tools only).

## 7. Constraints
- Cost: free only — local models or free API tiers; no paid services.
- Time: 4 weeks at 5–6 hours/day.
- Hardware: Lenovo IdeaPad Slim 5, Intel Core Ultra 5, Intel Arc integrated graphics, 16 GB RAM (no NVIDIA GPU).
- Skills: strong in FastAPI/Postgres/Docker; new to embeddings, RAG, agents.
