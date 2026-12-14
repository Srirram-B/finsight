"""Try the three buttons of the LLM gateway: run  uv run python -m scripts.llm_demo

Afterwards, open logs/llm_calls.jsonl to see one line per call.
"""

import asyncio

from pydantic import BaseModel

from app.llm.client import get_llm_client

PAGES = "[p.4] Headcount rose to 6,00,000 employees.\n[p.7] Attrition dropped to 12.5 percent."
MESSAGES = [
    {"role": "system", "content": "You are a financial analyst. Answer ONLY from the pages and cite page numbers."},
    {"role": "user", "content": f"Pages:\n{PAGES}\n\nQuestion: Did employees leave the company?"},
]


class Answer(BaseModel):
    answer: str
    pages: list[int]
    found: bool


async def main() -> None:
    llm = get_llm_client()
    print(f"Model: {llm.model}\n")

    print("1) generate  (wait for the whole answer)")
    response = await llm.generate(MESSAGES)
    print(f"   {response.text}")
    print(f"   tokens in/out: {response.input_tokens}/{response.output_tokens}, "
          f"time: {response.latency_s:.1f}s, cost: ₹{response.cost}\n")

    print("2) stream  (watch it being written)")
    print("   ", end="")
    async for piece in llm.stream(MESSAGES):
        print(piece, end="", flush=True)
    print("\n")

    print("3) generate_structured  (checked JSON)")
    parsed, response = await llm.generate_structured(MESSAGES, Answer)
    print(f"   answer={parsed.answer!r}")
    print(f"   pages={parsed.pages}, found={parsed.found}   ({response.latency_s:.1f}s)")
    print("\nNow open logs/llm_calls.jsonl to see every call that was logged.")


if __name__ == "__main__":
    asyncio.run(main())
