# Changelog

## [0.1.0] — Day 1: Workflow Primitives, Routing & Parallel Fan-Out
### Added
- Strict Pydantic v2 ticket, routing, and domain extraction contracts (`src/models.py`).
- Dual-mode `StructuredLLMClient` supporting live JSON Schema endpoints and offline mock mode (`src/config.py`).
- Two-stage deterministic + LLM ticket classifier with confidence fallback gate (`src/router.py`).
- Parallel `asyncio.gather` worker pipeline with per-worker exception isolation (`src/pipeline.py`).
- 14 unit and integration tests (`tests/`), 30 labeled ticket fixtures (`fixtures/day1/`), baseline telemetry (`traces/day1/`), and ADRs `001`–`002` (`docs/adr/`).

## [0.2.0] — Day 2: Type-Safe Tool Boundaries & Schema Enforcement
### Added
- Strict Pydantic v2 tool input/output schemas with `Decimal` bounds and regex constraints (`src/schemas.py`).
- `ToolDependencies` dependency injection protocol (`src/dependencies.py`).
- `InMemoryLedgerStore`, `fetch_ledger_entry`, and idempotent `draft_adjustment` with `$100.00` approval ceiling (`src/tools.py`).
- Compact `ValidationError` diff formatter and `execute_with_schema_retry` (`max_retries=3`) wrapper (`src/validation.py`).
- 20 new unit tests (`test_schemas.py`, `test_tools.py`, `test_validation.py`), 10 Day 2 fixtures, 8 telemetry artifacts (`traces/day2/`), and ADRs `003`–`004`.
