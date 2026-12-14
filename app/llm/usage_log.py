"""Usage log (spec 002, section 4): one JSON line per LLM call.

Open logs/llm_calls.jsonl in any editor to see every call: model, tokens, time, cost.
"""

import json
from datetime import UTC, datetime
from pathlib import Path


def log_call(path: str | Path, **fields: object) -> None:
    """Append one record to the JSON-lines log file, creating the folder if needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"time": datetime.now(UTC).isoformat(timespec="seconds"), **fields}
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")
