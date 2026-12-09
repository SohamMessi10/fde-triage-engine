# ADR-003: Strict Pydantic v2 Tool Boundaries & Error-Diff Retries

- **Status:** Accepted
- **Date:** 2026-12-08

## Context
LLM tool calls frequently emit signed negative numbers for refunds, non-standard invoice formats, unsupported currency codes, or hallucinated extra flags. Passing raw dictionaries directly to ledger mutations risks silent data corruption, while feeding raw Python tracebacks back to the model wastes context tokens.

## Decision
1. Enforce `ConfigDict(extra="forbid")`, `Decimal` fixed-point bounds (`0.00 < amount <= 50000.00`), ISO currency enums (`USD`, `EUR`, `GBP`), and regex-constrained identifiers (`^INV-\d{4}-\d{4}$`, `^ten_[a-z0-9_]{3,32}$`) in `src/schemas.py`.
2. Format `ValidationError` exceptions into compact field-path diffs (`src/validation.py`) without stack frames, and bound self-correction loops at `max_retries = 3` (`SchemaRetryExhaustedError`).

## Consequences
- All 5 malformed payload classes are blocked in sub-millisecond local validation before touching ledger state.
- Transient formatting mistakes self-heal on attempt 2 while persistent schema failures abort deterministically.
