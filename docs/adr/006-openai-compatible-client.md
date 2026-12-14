# ADR-006: One OpenAI-compatible client for every LLM provider
Status: Accepted · 2026-12-14

- Context: Ollama, Groq and Gemini all accept the OpenAI chat-completions request format.
  Free cloud limits change often, so FinSight must be able to switch provider quickly.
- Decision: use the official `openai` Python package (AsyncOpenAI, per ADR-003) inside our own
  LLMClient. The provider is chosen only by LLM_BASE_URL, LLM_API_KEY and LLM_MODEL in .env.
- Alternatives: each provider's own SDK (more code, harder to switch); LangChain wrappers
  (extra abstraction to learn before we understand the basics).
- Consequences: + switching provider is a config change; + one place for retries, errors and
  logging. − provider-only features (e.g. Ollama's exact timings) are not used; we measure time ourselves.
