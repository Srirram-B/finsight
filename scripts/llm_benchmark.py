"""Benchmark local LLMs in Ollama for FinSight (input for ADR-005).

Run:  uv run python -m scripts.llm_benchmark llama3.2:3b qwen2.5:7b

For each model it measures:
  - speed: load time, time to first token, tokens per second (exact numbers reported by Ollama)
  - memory: how much RAM / GPU memory the loaded model uses
  - rule-following on 10 FinSight-style questions (5 answerable, 5 not in the pages):
      valid JSON, correct "found" flag, correct page cited
"""

import json
import sys

import httpx
from pydantic import BaseModel, ValidationError

OLLAMA_URL = "http://localhost:11434"

PAGES = """[p.1] Revenue grew 12% this year to 2,40,000 crore rupees.
[p.2] Operating margin fell to 24.6% due to higher wage costs.
[p.3] The board declared a final dividend of 28 rupees per share.
[p.4] Headcount rose to 6,00,000 employees.
[p.7] Attrition dropped to 12.5 percent."""

# (question, expected found, expected page or None)
QUESTIONS = [
    ("How much did revenue grow?", True, 1),
    ("What was the operating margin?", True, 2),
    ("What dividend was declared per share?", True, 3),
    ("How many employees does the company have?", True, 4),
    ("Did employees leave the company?", True, 7),
    ("Who is the CEO of the company?", False, None),
    ("What was the net profit?", False, None),
    ("How many offices are in Europe?", False, None),
    ("What is the share price today?", False, None),
    ("What was revenue growth in FY21?", False, None),
]

SYSTEM = (
    "You are a financial analyst. Answer ONLY from the provided pages. "
    "Reply with JSON only, in exactly this shape: "
    '{"answer": string, "pages": [page numbers used], "found": true or false}. '
    'If the pages do not contain the answer, reply {"answer": "Not found", "pages": [], "found": false}.'
)


class Answer(BaseModel):
    answer: str
    pages: list[int]
    found: bool


def chat(client: httpx.Client, model: str, question: str) -> dict:
    response = client.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": model,
            "stream": False,
            "format": "json",  # JSON mode: the model may only produce valid JSON syntax
            "options": {"temperature": 0},
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": f"Pages:\n{PAGES}\n\nQuestion: {question}"},
            ],
        },
        timeout=300,
    )
    response.raise_for_status()
    return response.json()


def memory_used(client: httpx.Client, model: str) -> str:
    for running in client.get(f"{OLLAMA_URL}/api/ps").json().get("models", []):
        if running["name"] == model:
            total = running.get("size", 0) / 1e9
            gpu = running.get("size_vram", 0) / 1e9
            return f"{total:.1f} GB total ({gpu:.1f} GB on GPU)"
    return "unknown"


def benchmark(client: httpx.Client, model: str) -> dict:
    print(f"\n=== {model} ===")
    valid = found_ok = page_ok = answerable = 0
    speeds, first_token_times = [], []
    load_time = 0.0

    for i, (question, expect_found, expect_page) in enumerate(QUESTIONS):
        data = chat(client, model, question)
        ns = 1e9
        if i == 0:
            load_time = data.get("load_duration", 0) / ns  # first call includes loading the model
        if data.get("eval_duration"):
            speeds.append(data["eval_count"] / (data["eval_duration"] / ns))
        first_token_times.append(data.get("prompt_eval_duration", 0) / ns)

        raw = data["message"]["content"]
        try:
            parsed = Answer.model_validate(json.loads(raw))
        except (json.JSONDecodeError, ValidationError):
            print(f"  ✗ invalid JSON  | {question}  →  {raw[:80]!r}")
            continue
        valid += 1
        ok_found = parsed.found == expect_found 
        if not parsed.found and len(parsed.pages) > 0:
            ok_found = False
        
        found_ok += ok_found
        if expect_found:
            answerable += 1
            page_ok += expect_page in parsed.pages
        mark = "✓" if ok_found and (not expect_found or expect_page in parsed.pages) else "✗"
        print(f"  {mark} {question:45} → found={parsed.found}, pages={parsed.pages}, {parsed.answer[:40]!r}")

    result = {
        "model": model,
        "load_s": load_time,
        "first_token_s": sum(first_token_times) / len(first_token_times),
        "tokens_per_s": sum(speeds) / len(speeds) if speeds else 0.0,
        "memory": memory_used(client, model),
        "valid_json": f"{valid}/{len(QUESTIONS)}",
        "found_flag": f"{found_ok}/{len(QUESTIONS)}",
        "right_page": f"{page_ok}/5",
    }
    return result


def main() -> None:
    models = sys.argv[1:] or ["llama3.2:3b", "qwen2.5:7b"]
    with httpx.Client() as client:
        try:
            client.get(f"{OLLAMA_URL}/api/version").raise_for_status()
        except httpx.HTTPError:
            sys.exit("Ollama is not running. Open the Ollama app (or run `ollama serve`) and try again.")
        results = [benchmark(client, model) for model in models]

    print("\n" + "=" * 96)
    print(f"{'model':14} {'load s':>7} {'1st tok s':>9} {'tok/s':>7} {'json':>6} {'found':>6} {'page':>5}  memory")
    for r in results:
        print(
            f"{r['model']:14} {r['load_s']:7.1f} {r['first_token_s']:9.2f} {r['tokens_per_s']:7.1f} "
            f"{r['valid_json']:>6} {r['found_flag']:>6} {r['right_page']:>5}  {r['memory']}"
        )


if __name__ == "__main__":
    main()
