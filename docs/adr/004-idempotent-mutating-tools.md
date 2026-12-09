# ADR-004: Idempotent Mutating Tools & Single-Call Approval Ceilings

- **Status:** Accepted
- **Date:** 2026-12-08

## Context
Network retries or agent re-planning loops can invoke mutating billing tools (`draft_adjustment`) multiple times for the same incident, creating duplicate financial adjustments or silently altering committed parameters.

## Decision
1. Require a client-supplied `idempotency_key` on every `AdjustmentDraftInput` (`src/tools.py`) and store a SHA-256 fingerprint of the canonical payload in `ToolDependencies.idempotency_store`.
2. Exact replays return the cached `AdjustmentDraftOutput` (`replayed_from_cache=True`) with zero additional ledger writes; reusing a key with mutated fields raises `IdempotencyConflictError`.
3. Enforce a `single_call_auto_limit` (`$100.00` default) in `ToolDependencies`: adjustments above the ceiling automatically transition to `status="pending_approval"`.

## Consequences
- Mutating operations are safe under retry storms and fail closed on conflicting replay payloads.
- High-value adjustments cannot be auto-finalized without human sign-off.
