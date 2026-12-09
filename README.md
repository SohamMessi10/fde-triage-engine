# fde-triage-engine

## Day 1 Baseline Metrics (30-Ticket Corpus)
- **Routing Accuracy:** 96.7% (29/30; remaining hybrid billing/portal-access overlap `FIX-016` informs Day 2 multi-intent handling)
- **Zero-Token Deterministic Routes:** 16/30 tickets bypassed router LLM inference
- **Fault Isolation:** Verified via `asyncio.gather(..., return_exceptions=True)` unit tests
- **Detailed Artifacts:** See `traces/day1/DAY1_METRICS.md` and `docs/architecture-day1.md`

## Day 2 Milestones: Type-Safe Tool Boundaries & Schema Enforcement
- **Strict Pydantic v2 Contracts (`src/schemas.py`):** Fixed-point `Decimal` amounts, regex-validated `InvoiceId` / `TenantId`, ISO `CurrencyCode`, and `extra="forbid"`.
- **Dependency Injection & Idempotency (`src/dependencies.py`, `src/tools.py`):** `ToolDependencies` container with SHA-256 payload fingerprinting (`IdempotencyConflictError` on mutation) and `$100.00` single-call auto-approval gating.
- **Bounded Self-Correction (`src/validation.py`):** Compact field-path error diffs (`format_validation_diff`) capped at `max_retries=3`.
- **Detailed Artifacts:** See `traces/day2/DAY2_METRICS.md` and `docs/adr/003-strict-pydantic-tool-boundaries.md`.
