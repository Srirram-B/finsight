# 005 — Evaluation (golden set + scoreboard)
Status: Approved · 2026-12-17

## 1. Purpose
Judge every change to FinSight with numbers from a fixed exam, instead of trying one question by hand.

## 2. Golden set (evals/golden_set.jsonl, D18)
32 questions about the TCS Integrated Annual Report 2025-26 (tcs_annual_report_fy26.pdf):
26 answerable + 6 not in the report (cricket, share price, Infosys, FY 2030 revenue, Wipro, Google's CEO).
Each row: id, question, answerable, expected_pages (every PDF page that states the answer — found by
searching the extracted text, any one counts as a hit), must_include (facts that must appear, e.g. "4.6%").
Facts avoid the ₹ sign because some pages extract it as "H" or "J".

## 3. Metrics (evals/metrics.py, D19 — exact checks, no AI judge yet)
- hit@k: an expected page is among the k retrieved chunks
- MRR: mean of 1/rank of the first expected page (0 if none)
- answer_accuracy (answerable): found AND every must_include fact is in the answer
- not_found_accuracy (unanswerable): the answer is "not found"
- wrongly_not_found: answerable questions answered "not found"
- citation_precision: share of cited pages that are expected pages (written by Sriram)
- avg_seconds

## 4. Runner (evals/run_evals.py)
--mode retrieval (search only, fast) | --mode full (search + LLM); --k; --label; --limit.
Each run is saved to evals/reports/<date>_<label>_<mode>_k<k>.json and committed (D20).

## 5. Test database (tests/conftest.py, D21)
Tests use finsight_test in the same Postgres container, created and migrated automatically;
the real database (with the loaded report) is never touched by tests.
