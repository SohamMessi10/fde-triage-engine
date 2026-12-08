# Day 1 Operations & Troubleshooting Runbook

## 1. Upstream Provider Timeouts (`httpx.TimeoutException`)
- **Symptom:** Live classification calls exceed `FDE_TIMEOUT_SECONDS` (default `10.0s`).
- **Mitigation:** Lower `FDE_TIMEOUT_SECONDS` to `4.0` for interactive queues or enable `FDE_MOCK_MODE=1` during local regression testing.

## 2. Spike in `manual_triage` Escalations
- **Symptom:** High share of tickets returning `route_source: "fallback"`.
- **Diagnosis:** Inspect `RoutingDecision.rationale` in `traces/day1/` to determine whether incoming ticket templates lack standard keywords or `FDE_CONFIDENCE_THRESHOLD` (`0.75`) is calibrated too high.

## 3. Partial Worker Errors (`TriageResult.worker_errors` non-empty)
- **Symptom:** Ticket returns a valid `routing` decision while `policy_clauses` is empty and `worker_errors` contains a worker exception.
- **Action:** Safe to enqueue for downstream processing if `routing.category` and `extraction` succeeded; alert on repeated policy worker errors.
