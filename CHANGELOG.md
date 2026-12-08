# Changelog

## [0.1.0] — Day 1: Workflow Primitives, Routing & Parallel Fan-Out
### Added
- Strict Pydantic v2 ticket, routing, and domain extraction contracts (`src/models.py`).
- Dual-mode `StructuredLLMClient` supporting live JSON Schema endpoints and offline mock mode (`src/config.py`).
- Two-stage deterministic + LLM ticket classifier with confidence fallback gate (`src/router.py`).
- Parallel `asyncio.gather` worker pipeline with per-worker exception isolation (`src/pipeline.py`).
- 14 unit and integration tests (`tests/`), 30 labeled ticket fixtures (`fixtures/day1/`), baseline telemetry (`traces/day1/`), and ADRs `001`–`002` (`docs/adr/`).
