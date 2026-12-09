from __future__ import annotations

import re

from src.config import StructuredLLMClient
from src.models import RawTicket, RoutingDecision, TicketCategory

INVOICE_PATTERN = re.compile(r"\bINV-\d{4}-\d{4}\b", re.IGNORECASE)
IAM_PATTERN = re.compile(r"\b(iam|sso|rbac|okta|prod-db)\b", re.IGNORECASE)


def deterministic_prefilter(ticket: RawTicket) -> RoutingDecision | None:
    combined = f"{ticket.subject}\n{ticket.body}"

    if match := INVOICE_PATTERN.search(combined):
        return RoutingDecision(
            category=TicketCategory.BILLING_DISCREPANCY,
            confidence=1.0,
            route_source="deterministic",
            rationale=f"Matched explicit invoice identifier {match.group(0).upper()}",
        )

    if match := IAM_PATTERN.search(combined):
        return RoutingDecision(
            category=TicketCategory.ACCESS_REQUEST,
            confidence=1.0,
            route_source="deterministic",
            rationale=f"Matched explicit access keyword '{match.group(0).lower()}'",
        )

    return None


ROUTER_SYSTEM_PROMPT = (
    "Classify the incoming operational support ticket into billing_discrepancy, "
    "access_request, or general_inquiry. Return strict JSON matching RoutingDecision."
)


async def classify_ticket(
    ticket: RawTicket,
    client: StructuredLLMClient,
    confidence_threshold: float | None = None,
) -> RoutingDecision:
    threshold = (
        confidence_threshold
        if confidence_threshold is not None
        else client.settings.confidence_threshold
    )

    if deterministic := deterministic_prefilter(ticket):
        return deterministic

    prompt = f"Subject: {ticket.subject}\nSender: {ticket.sender}\nBody:\n{ticket.body}"
    decision = await client.complete_structured(ROUTER_SYSTEM_PROMPT, prompt, RoutingDecision)

    if decision.confidence < threshold:
        return RoutingDecision(
            category=TicketCategory.MANUAL_TRIAGE,
            confidence=decision.confidence,
            route_source="fallback",
            rationale=f"Confidence {decision.confidence:.2f} below threshold {threshold:.2f}: {decision.rationale}",
        )

    return decision
