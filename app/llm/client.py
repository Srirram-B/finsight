"""LLM gateway (spec 002): the one place every LLM call in FinSight goes through.

Three buttons:
  generate             -> the full answer as text
  stream               -> the answer piece by piece, as it is written
  generate_structured  -> the answer as checked JSON (Pydantic), with one retry
Every call is written to the usage log.
"""

import time
from collections.abc import AsyncIterator
from dataclasses import dataclass
from functools import lru_cache
from typing import TypeVar

import openai
from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.llm.usage_log import log_call

Message = dict[str, str]  # {"role": "system" | "user" | "assistant", "content": "..."}
SchemaT = TypeVar("SchemaT", bound=BaseModel)


class LLMError(Exception):
    """The LLM could not be reached or returned an error."""


class StructuredOutputError(LLMError):
    """The LLM did not return valid JSON for the schema, even after one retry."""


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_s: float
    cost: float


class LLMClient:
    def __init__(
        self,
        client: AsyncOpenAI,
        model: str,
        log_path: str,
        cost_per_1m_input: float = 0.0,
        cost_per_1m_output: float = 0.0,
    ) -> None:
        self._client = client
        self.model = model
        self._log_path = log_path
        self._cost_in = cost_per_1m_input
        self._cost_out = cost_per_1m_output

    # ---------- button 1: full answer ----------
    async def generate(
        self,
        messages: list[Message],
        temperature: float = 0,
        max_tokens: int | None = None,
        json_mode: bool = False,
        _kind: str = "generate",
    ) -> LLMResponse:
        start = time.perf_counter()
        try:
            options: dict = {}  # only send optional settings that are actually set
            if max_tokens is not None:
                options["max_tokens"] = max_tokens
            if json_mode:
                # JSON mode: the model may only produce valid JSON syntax (not yet our shape)
                options["response_format"] = {"type": "json_object"}
            completion = await self._client.chat.completions.create(
                model=self.model, messages=messages, temperature=temperature, **options
            )
        except openai.OpenAIError as exc:
            self._log(_kind, 0, 0, time.perf_counter() - start, ok=False)
            raise self._friendly_error(exc) from exc

        latency = time.perf_counter() - start
        usage = completion.usage
        input_tokens = usage.prompt_tokens if usage else 0
        output_tokens = usage.completion_tokens if usage else 0
        self._log(_kind, input_tokens, output_tokens, latency, ok=True)
        return LLMResponse(
            text=completion.choices[0].message.content or "",
            model=self.model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_s=latency,
            cost=self._cost(input_tokens, output_tokens),
        )

    # ---------- button 2: answer piece by piece ----------
    async def stream(self, messages: list[Message], temperature: float = 0) -> AsyncIterator[str]:
        start = time.perf_counter()
        input_tokens = output_tokens = 0
        try:
            chunks = await self._client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                stream=True,
                stream_options={"include_usage": True},  # token counts arrive in the last chunk
            )
            async for chunk in chunks:
                if chunk.usage:
                    input_tokens, output_tokens = chunk.usage.prompt_tokens, chunk.usage.completion_tokens
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except openai.OpenAIError as exc:
            self._log("stream", input_tokens, output_tokens, time.perf_counter() - start, ok=False)
            raise self._friendly_error(exc) from exc
        self._log("stream", input_tokens, output_tokens, time.perf_counter() - start, ok=True)

    # ---------- button 3: checked JSON, with one retry ----------
    async def generate_structured(
        self, messages: list[Message], schema: type[SchemaT]
    ) -> tuple[SchemaT, LLMResponse]:
        instruction = {
            "role": "system",
            "content": "Reply with JSON only, matching this JSON schema:\n"
            + str(schema.model_json_schema()),
        }
        attempt_messages = [instruction, *messages]

        response = await self.generate(attempt_messages, json_mode=True, _kind="structured")
        try:
            return schema.model_validate_json(response.text), response
        except ValidationError as first_error:
            # Retry once: show the model its own answer and exactly what was wrong with it.
            retry_messages = [
                *attempt_messages,
                {"role": "assistant", "content": response.text},
                {
                    "role": "user",
                    "content": f"That JSON was invalid: {first_error.errors(include_url=False)}. "
                    "Reply again with corrected JSON only.",
                },
            ]
        retry = await self.generate(retry_messages, json_mode=True, _kind="structured_retry")
        try:
            return schema.model_validate_json(retry.text), retry
        except ValidationError as second_error:
            raise StructuredOutputError(
                f"Invalid JSON after one retry: {second_error.errors(include_url=False)}"
            ) from second_error

    # ---------- helpers ----------
    def _cost(self, input_tokens: int, output_tokens: int) -> float:
        return (input_tokens * self._cost_in + output_tokens * self._cost_out) / 1_000_000

    def _log(self, kind: str, input_tokens: int, output_tokens: int, latency: float, ok: bool) -> None:
        log_call(
            self._log_path,
            model=self.model,
            kind=kind,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_s=round(latency, 3),
            cost=self._cost(input_tokens, output_tokens),
            ok=ok,
        )

    def _friendly_error(self, exc: openai.OpenAIError) -> LLMError:
        if isinstance(exc, openai.APIConnectionError):  # includes timeouts
            return LLMError(f"Cannot reach the LLM ({exc.__class__.__name__}). Is Ollama running?")
        if isinstance(exc, openai.NotFoundError):
            return LLMError(f"Model '{self.model}' not found. Did you run: ollama pull {self.model}?")
        return LLMError(f"LLM error: {exc}")


@lru_cache
def get_llm_client() -> LLMClient:
    """Build the gateway once from .env settings and reuse it."""
    settings = get_settings()
    return LLMClient(
        client=AsyncOpenAI(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            timeout=settings.llm_timeout_s,
            max_retries=2,  # the SDK retries network hiccups itself; JSON retries are ours
        ),
        model=settings.llm_model,
        log_path=settings.llm_log_path,
        cost_per_1m_input=settings.llm_cost_per_1m_input,
        cost_per_1m_output=settings.llm_cost_per_1m_output,
    )
