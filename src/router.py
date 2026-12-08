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
