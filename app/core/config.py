"""Application settings, read from environment variables or a .env file.

One place for configuration: no other module reads os.environ directly.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "FinSight"
    database_url: str = "postgresql+asyncpg://finsight:finsight@localhost:5433/finsight"

    # Embeddings (ADR-001)
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_query_prefix: str = "Represent this sentence for searching relevant passages: "

    # LLM gateway (spec 002, ADR-005, ADR-006)
    llm_base_url: str = "http://localhost:11434/v1"  # Ollama's OpenAI-compatible API
    llm_api_key: str = "ollama"  # Ollama ignores it; cloud providers need a real key
    llm_model: str = "qwen2.5:7b"
    llm_timeout_s: float = 120
    llm_cost_per_1m_input: float = 0.0  # rupees per million tokens; 0 for local models
    llm_cost_per_1m_output: float = 0.0
    llm_log_path: str = "logs/llm_calls.jsonl"


@lru_cache
def get_settings() -> Settings:
    """Build the settings once and reuse them everywhere."""
    return Settings()
