# ADR-008: Run qwen2.5:7b on the Intel Arc GPU
Status: Accepted · 2026-12-19

## Context
On the CPU, one answer took ~86–110 s — too slow for evals (32 questions) and for agents (10–20 calls).
Ollama skips integrated GPUs by default; the laptop's Intel Arc is integrated. Setting
OLLAMA_IGPU_ENABLE=1 made `ollama ps` show qwen2.5:7b at 100% GPU (4.8 GB).

## Evidence (evals, same 5 questions, k=5, charger plugged in)
| run | avg seconds | answer accuracy | citation precision |
|---|---|---|---|
| CPU | 86.5 | 0.6 | 0.542 |
| GPU | 24.8 (first question 52 s incl. loading; then 15–20 s) | 0.6 | 0.542 |
Same answers and scores: temperature 0 makes the model's output the same on CPU and GPU.

## Decision
Keep qwen2.5:7b (ADR-005) and run it on the Intel Arc GPU via OLLAMA_IGPU_ENABLE=1 (Windows user env var).

## Consequences
+ ~3.5× faster overall (~5× once warm); the full 32-question eval drops from ~1 h to ~12 min.
− Ollama's Vulkan support on Intel Arc is experimental; crashes have been reported under heavy streaming.
  Fallback: `setx OLLAMA_IGPU_ENABLE 0` and restart Ollama (CPU, same answers, slower).
− Must be plugged in with Windows power mode "Best performance" for stable speed.
