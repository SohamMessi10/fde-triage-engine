# ADR-001: Deterministic Routing Before Autonomous Loops

- **Status:** Accepted
- **Date:** 2026-12-08

## Context
Unconstrained multi-turn agent loops introduce nondeterministic branching, higher latency, and unnecessary token spend on operational tickets that already contain unambiguous identifiers (such as `INV-YYYY-NNNN` or explicit IAM/SSO system tags).

## Decision
Decompose ticket triage into a two-tier classifier (`src/router.py`):
1. **Deterministic Pre-Filter:** Regex matching on explicit invoice and IAM tokens routes high-certainty tickets at `confidence = 1.0` with zero LLM token usage.
2. **Bounded Structured Classifier + Confidence Gate:** Remaining tickets invoke a single structured classification call. Any result below `confidence_threshold` (`0.75`) routes deterministically to `TicketCategory.MANUAL_TRIAGE`.

## Consequences
- Over half of the Day 1 benchmark corpus resolves routing without an LLM call.
- Ambiguous requests fail closed into human triage instead of triggering speculative downstream tool mutations.
