# 002 — LLM Module (gateway)
Status: Approved · 2026-12-14

## 1. Purpose
One place through which every LLM call in FinSight goes: same interface for any
provider, structured output with validation, and a log entry for every call.

## 2. Configuration (.env)
- LLM_BASE_URL   default http://localhost:11434/v1   (Ollama's OpenAI-compatible API)
- LLM_API_KEY    default "ollama"                    (Ollama ignores it; cloud providers need a real key)
- LLM_MODEL      default qwen2.5:7b                   (ADR-005)
- LLM_TIMEOUT_S  default 120
- LLM_COST_PER_1M_INPUT / LLM_COST_PER_1M_OUTPUT   default 0 (local = free)
- LLM_LOG_PATH   default logs/llm_calls.jsonl

## 3. Interface (app/llm/client.py)
- LLMClient.generate(messages, temperature=0, max_tokens=None) -> LLMResponse
- LLMClient.stream(messages, temperature=0) -> pieces of text as they arrive
- LLMClient.generate_structured(messages, schema) -> (parsed object, LLMResponse)
    - asks for JSON (JSON mode + the schema in a system message), validates with Pydantic
    - if invalid: retries ONCE, showing the model its answer and the validation errors
    - if still invalid: raises StructuredOutputError
- LLMResponse: text, model, input_tokens, output_tokens, latency_s, cost
- Errors: LLMError with a clear message ("Is Ollama running?", "Did you run: ollama pull …?")

## 4. Usage log (app/llm/usage_log.py)
Every LLM API call appends one line to logs/llm_calls.jsonl:
{time, model, kind (generate | stream | structured | structured_retry), input_tokens, output_tokens, latency_s, cost, ok}

## 5. Acceptance tests (tests/test_llm.py)
- T1. generate returns non-empty text, token counts > 0, latency > 0.            (real model)
- T2. temperature 0: the same question twice gives the same answer.              (real model — written by Sriram)
- T3. generate_structured returns a valid object for a benchmark question.       (real model)
- T4. bad JSON once, then good JSON → succeeds after 1 retry.                    (fake model)
- T5. bad JSON twice → StructuredOutputError.                                    (fake model)
- T6. stream yields more than one piece, and the pieces contain the answer.      (real model)
- T7. server not reachable → LLMError saying so; failure is logged.              (fake model)
- T8. every call writes exactly one log line.                                    (fake model)

## 6. Out of scope (for now)
- RAG prompts and the /ask endpoint (Day 4).
- Routing between models (3B for small jobs) — later.
- Cloud providers — re-benchmark before Week 3 (ADR-005).
