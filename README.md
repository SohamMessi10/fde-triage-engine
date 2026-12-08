# fde-triage-engine

## Day 1 Baseline Metrics (30-Ticket Corpus)
- **Routing Accuracy:** 96.7% (29/30; remaining hybrid billing/portal-access overlap `FIX-016` informs Day 2 multi-intent handling)
- **Zero-Token Deterministic Routes:** 16/30 tickets bypassed router LLM inference
- **Fault Isolation:** Verified via `asyncio.gather(..., return_exceptions=True)` unit tests
- **Detailed Artifacts:** See `traces/day1/DAY1_METRICS.md` and `docs/architecture-day1.md`
