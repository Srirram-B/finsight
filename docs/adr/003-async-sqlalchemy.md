# ADR-003: Async SQLAlchemy with asyncpg
Status: Accepted · 2026-12-10

- Context: Agent runs wait seconds on LLM calls and stream results; a blocking
  server would hold one worker per waiting request.
- Decision: Async SQLAlchemy 2.0 with the asyncpg driver, async FastAPI endpoints.
- Alternatives: Sync SQLAlchemy (familiar, but blocks during waits).
- Consequences: + many concurrent requests on one process; − must use await
  everywhere and avoid blocking calls inside async code.
