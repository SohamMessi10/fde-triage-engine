from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path

from src.config import StructuredLLMClient
from src.models import RawTicket
from src.pipeline import percentile, process_ticket


def _sample_tickets(count: int) -> list[RawTicket]:
    templates = [
        ("INV-2026-0101", "Duplicate charge of $240.00 USD on monthly invoice"),
        ("Prod warehouse access", "Requesting read access to prod warehouse_db"),
        ("SLA policy question", "What is the standard turnaround time for account updates?"),
    ]
    tickets: list[RawTicket] = []
    for i in range(count):
        subj, body = templates[i % len(templates)]
        tickets.append(
            RawTicket(
                ticket_id=f"BENCH-{i + 1:03d}",
                sender=f"user{i + 1}@acme.com",
                subject=subj,
                body=body,
            )
        )
    return tickets


async def run_benchmark(count: int) -> dict:
    tickets = _sample_tickets(count)

    seq_client = StructuredLLMClient()
    t0 = time.perf_counter()
    [await process_ticket(t, seq_client) for t in tickets]
    seq_total_ms = round((time.perf_counter() - t0) * 1000, 3)

    par_client = StructuredLLMClient()
    t1 = time.perf_counter()
    par_results = await asyncio.gather(*(process_ticket(t, par_client) for t in tickets))
    par_total_ms = round((time.perf_counter() - t1) * 1000, 3)

    latencies = [r.latency_ms for r in par_results]
    return {
        "tickets": count,
        "sequential_total_ms": seq_total_ms,
        "parallel_total_ms": par_total_ms,
        "p50_ticket_ms": percentile(latencies, 0.50),
        "p95_ticket_ms": percentile(latencies, 0.95),
        "total_tokens": par_client.tokens_used,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="FDE Automated Ops & Reconciliation Triage CLI")
    parser.add_argument("--ticket", type=str, help="JSON string or path to a ticket JSON file")
    parser.add_argument("--benchmark", type=int, default=0, help="Run N-ticket latency benchmark")
    args = parser.parse_args()

    if args.ticket:
        path = Path(args.ticket)
        raw = path.read_text(encoding="utf-8") if path.exists() else args.ticket
        ticket = RawTicket.model_validate_json(raw)
        result = asyncio.run(process_ticket(ticket))
        print(result.model_dump_json(indent=2))
    elif args.benchmark > 0:
        report = asyncio.run(run_benchmark(args.benchmark))
        print(json.dumps(report, indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
