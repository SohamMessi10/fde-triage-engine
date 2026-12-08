# ADR-002: Structured Output Contracts Without Heavy Frameworks

- **Status:** Accepted
- **Date:** 2026-12-08

## Context
Adopting high-level agent orchestration frameworks on Day 1 obscures prompt boundaries, error propagation, and per-node token accounting.

## Decision
Implement Day 1 primitives using plain Python `asyncio`, `httpx`, and Pydantic v2 models (`ConfigDict(extra="forbid")`) in `src/models.py` and `src/config.py`, supporting both OpenAI-compatible JSON Schema responses and deterministic offline mock inference (`FDE_MOCK_MODE=1`).

## Consequences
- Every module is testable offline in milliseconds without external network dependencies.
- Introducing stateful graph orchestration on Day 3 has a clean baseline (`traces/day1/DAY1_METRICS.md`) against which any added latency or token overhead must be justified.
