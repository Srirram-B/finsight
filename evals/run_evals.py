"""Run the golden-set exam and print a scoreboard (spec 005, Component 13).

    uv run python -m evals.run_evals --mode retrieval --label baseline        (fast: search only, ~1 min)
    uv run python -m evals.run_evals --mode full --label baseline             (search + LLM, ~1 hour on CPU)
    uv run python -m evals.run_evals --mode full --label k3 --k 3 --limit 5   (quick try on 5 questions)

Every run is saved in evals/reports/ so improvements can be compared over time (D20).
"""

import argparse
import asyncio
import json
import time
from datetime import datetime
from pathlib import Path

from app.db.session import SessionLocal
from app.llm.client import get_llm_client
from app.rag.answer import answer_from_results
from app.rag.embeddings import get_embedder
from app.rag.vector_store import VectorStore
from evals.metrics import answer_contains_facts, citation_precision, hit_at_k, reciprocal_rank

GOLDEN = Path("evals/golden_set.jsonl")
REPORTS = Path("evals/reports")


def load_questions(limit: int | None) -> list[dict]:
    rows = [json.loads(line) for line in GOLDEN.read_text(encoding="utf-8").splitlines() if line.strip()]
    return rows[:limit] if limit else rows


def average(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 3) if values else None


async def run(mode: str, k: int, limit: int | None) -> list[dict]:
    questions = load_questions(limit)
    embedder, llm = get_embedder(), (get_llm_client() if mode == "full" else None)
    records = []
    async with SessionLocal() as session:
        store = VectorStore(session, embedder)
        for i, q in enumerate(questions, start=1):
            start = time.perf_counter()
            results = await store.search(q["question"], k=k)
            retrieved = [r.page_number for r in results]
            record = {"id": q["id"], "question": q["question"], "answerable": q["answerable"],
                      "expected_pages": q["expected_pages"], "retrieved_pages": retrieved}
            if q["answerable"]:
                record["hit"] = hit_at_k(retrieved, q["expected_pages"])
                record["reciprocal_rank"] = reciprocal_rank(retrieved, q["expected_pages"])

            if mode == "full":
                answer = await answer_from_results(q["question"], results, llm)
                cited = [c.page for c in answer.citations]
                record.update(answer=answer.answer, found=answer.found, cited_pages=cited,
                              input_tokens=answer.input_tokens, output_tokens=answer.output_tokens)
                if q["answerable"]:
                    record["correct"] = answer.found and answer_contains_facts(answer.answer, q["must_include"])
                    record["citation_precision"] = citation_precision(cited, q["expected_pages"])
                else:
                    record["correct"] = not answer.found  # the right answer is "not found"

            record["seconds"] = round(time.perf_counter() - start, 1)
            records.append(record)
            mark = {True: "✓", False: "✗"}.get(record.get("correct", record.get("hit")), "·")
            print(f"[{i:2}/{len(questions)}] {mark} {q['id']:15} {record['seconds']:6.1f}s  "
                  f"retrieved {retrieved}" + (f"  → {record['answer'][:60]!r}" if mode == "full" else ""))
    return records


def summarise(records: list[dict], mode: str, k: int) -> dict:
    answerable = [r for r in records if r["answerable"]]
    unanswerable = [r for r in records if not r["answerable"]]
    summary = {
        "questions": len(records),
        f"hit@{k}": average([float(r["hit"]) for r in answerable]),
        "MRR": average([r["reciprocal_rank"] for r in answerable]),
        "avg_seconds": average([r["seconds"] for r in records]),
    }
    if mode == "full":
        precisions = [r["citation_precision"] for r in answerable if r.get("citation_precision") is not None]
        summary.update({
            "answer_accuracy": average([float(r["correct"]) for r in answerable]),
            "not_found_accuracy": average([float(r["correct"]) for r in unanswerable]),
            "wrongly_not_found": sum(1 for r in answerable if not r["found"]),
            "citation_precision": average(precisions),
        })
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Score FinSight on the golden set.")
    parser.add_argument("--mode", choices=["retrieval", "full"], default="retrieval")
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--label", default="run", help='a name for this run, e.g. "baseline" or "gpu"')
    parser.add_argument("--limit", type=int, help="only the first N questions (for a quick try)")
    args = parser.parse_args()

    records = asyncio.run(run(args.mode, args.k, args.limit))
    summary = summarise(records, args.mode, args.k)

    REPORTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    path = REPORTS / f"{stamp}_{args.label}_{args.mode}_k{args.k}.json"
    path.write_text(json.dumps({"label": args.label, "mode": args.mode, "k": args.k,
                                "summary": summary, "records": records}, indent=2, ensure_ascii=False),
                    encoding="utf-8")

    print("\n================ SCOREBOARD ================")
    for name, value in summary.items():
        print(f"  {name:20} {value}")
    print(f"\nSaved: {path}")


if __name__ == "__main__":
    main()
