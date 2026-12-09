from __future__ import annotations

import asyncio
import time

from src.config import StructuredLLMClient
from src.extractors import (
    extract_access,
    extract_billing,
    extract_general,
    extract_policy_clauses,
    score_urgency,
)
from src.models import RawTicket, TicketCategory, TriageResult
from src.router import classify_ticket


async def _noop_extraction() -> None:
    return None


async def process_ticket(
    ticket: RawTicket, client: StructuredLLMClient | None = None
) -> TriageResult:
    start = time.perf_counter()
    llm = client or StructuredLLMClient()
    tokens_before = llm.tokens_used

    routing = await classify_ticket(ticket, llm)

    if routing.category == TicketCategory.BILLING_DISCREPANCY:
        domain_coro = extract_billing(ticket, llm)
    elif routing.category == TicketCategory.ACCESS_REQUEST:
        domain_coro = extract_access(ticket, llm)
    elif routing.category == TicketCategory.GENERAL_INQUIRY:
        domain_coro = extract_general(ticket, llm)
    else:
        domain_coro = _noop_extraction()

    extraction_res, policy_res, urgency_res = await asyncio.gather(
        domain_coro,
        extract_policy_clauses(ticket),
        score_urgency(ticket),
        return_exceptions=True,
    )

    worker_errors: list[str] = []
    if isinstance(extraction_res, BaseException):
        worker_errors.append(f"domain_extractor: {extraction_res}")
        extraction_val = None
    else:
        extraction_val = extraction_res

    if isinstance(policy_res, BaseException):
        worker_errors.append(f"policy_extractor: {policy_res}")
        policies = []
    else:
        policies = policy_res

    if isinstance(urgency_res, BaseException):
        worker_errors.append(f"urgency_scorer: {urgency_res}")
        urgency = 3
    else:
        urgency = urgency_res

    elapsed_ms = round((time.perf_counter() - start) * 1000, 3)
    return TriageResult(
        ticket_id=ticket.ticket_id,
        routing=routing,
        extraction=extraction_val,
        policy_clauses=policies,
        urgency_score=urgency,
        worker_errors=worker_errors,
        latency_ms=elapsed_ms,
        total_tokens=llm.tokens_used - tokens_before,
    )


def percentile(values: list[float], pct: float) -> float:
    ordered = sorted(values)
    idx = min(len(ordered) - 1, int(len(ordered) * pct))
    return ordered[idx]
