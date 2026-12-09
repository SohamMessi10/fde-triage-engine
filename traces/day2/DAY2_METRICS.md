# Day 2 Tool Boundary & Schema Telemetry Report

| Metric | Value |
| :--- | :--- |
| **Valid Schema Check (p50 / p95)** | 2.25 us / 2.42 us |
| **Malformed Rejection Check (p50 / p95)** | 2.83 us / 3.0 us |
| **Malformed Payloads Blocked** | 5 / 5 (100%) |
| **Recovery Transcripts Repaired (Attempt 2)** | 2 / 2 |
| **Idempotency Replay Writes (100 calls)** | 1 committed write |
| **Avg Cached Replay Latency** | 7.1 us |
| **Approval Ceiling ($100.00) Split** | 2 drafted, 1 pending_approval |
