# ADR-001: Local bge-small-en-v1.5 for embeddings
Status: Accepted · 2026-12-10

## Context
We need embeddings for chunks and queries. Budget is ₹0; it must run on a
16 GB laptop without an NVIDIA GPU. The vector size fixes the DB column.

## Decision
Use BAAI/bge-small-en-v1.5 locally (384 dims), behind the Embedder interface.

## Alternatives considered
- OpenAI text-embedding-3-small: better quality, but paid and needs internet.
- bge-base / bge-large: better quality, slower on CPU, 768/1024 dims.

## Consequences
+ Free, offline, fast on CPU, small storage (1.5 KB/chunk).
− Slightly lower retrieval quality than larger models.
− Changing the model later means a migration and re-embedding every chunk.
