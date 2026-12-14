# ADR-005: qwen2.5:7b (local, Ollama) as the default LLM
Status: Accepted · 2026-12-14

## Context
Budget is ₹0. The laptop has 16 GB RAM and Intel Arc integrated graphics; Ollama ran both
models on the CPU only. FinSight answers finance questions, where correct beats fast.

## Evidence (scripts/llm_benchmark.py, 10 questions: 5 answerable, 5 not in the pages)
| model | tok/s | 1st token | json | found (strict) | right page | memory |
|---|---|---|---|---|---|---|
| llama3.2:3b | 16.6–18.5 | 0.4 s | 10/10 | 5/10 | 5/5 | 2.6 GB |
| qwen2.5:7b | 7.7 | 1.4 s | 9/10 | 9/10 | 4/5 | 5.1 GB |
- llama3.2:3b cited pages on every "not found" answer and answered the attrition question wrongly.
- qwen2.5:7b followed the rules; one answer returned a number (6) instead of text — caught by
  Pydantic validation, which the gateway's one retry handles.

## Decision
qwen2.5:7b is the default model for Weeks 1–2. llama3.2:3b is kept for small, cheap steps later.
Re-benchmark against a free cloud model through the same client before Week 3 (agents).

## Consequences
+ Free, offline, better rule-following.
− About 15 s for a 100-token answer; agent runs (10–20 calls) would be slow → revisit in Week 3.
