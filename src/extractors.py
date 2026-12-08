from __future__ import annotations

from src.config import StructuredLLMClient
from src.models import (
    AccessExtraction,
    BillingExtraction,
    GeneralExtraction,
    RawTicket,
)

BILLING_PROMPT = "Extract invoice_id, disputed_amount, currency, and discrepancy_type from the ticket."
ACCESS_PROMPT = "Extract target_system, requested_role, and environment from the ticket."
GENERAL_PROMPT = "Summarize the inquiry topic, concise summary, and whether account lookup is needed."


async def extract_billing(ticket: RawTicket, client: StructuredLLMClient) -> BillingExtraction:
    prompt = f"Subject: {ticket.subject}\nBody: {ticket.body}"
    return await client.complete_structured(BILLING_PROMPT, prompt, BillingExtraction)


async def extract_policy_clauses(ticket: RawTicket) -> list[str]:
    text = f"{ticket.subject} {ticket.body}".lower()
    clauses: list[str] = []
    if any(w in text for w in ("refund", "overcharge", "duplicate", "invoice")):
        clauses.append("POL-FIN-01: Adjustments over $100 require supervisor approval")
    if any(w in text for w in ("prod", "admin", "database", "iam", "sso")):
        clauses.append("POL-SEC-04: Production access requires least-privilege review")
    if not clauses:
        clauses.append("POL-GEN-00: Standard 24-hour SLA response")
    return clauses


async def extract_access(ticket: RawTicket, client: StructuredLLMClient) -> AccessExtraction:
    prompt = f"Subject: {ticket.subject}\nBody: {ticket.body}"
    return await client.complete_structured(ACCESS_PROMPT, prompt, AccessExtraction)


async def extract_general(ticket: RawTicket, client: StructuredLLMClient) -> GeneralExtraction:
    prompt = f"Subject: {ticket.subject}\nBody: {ticket.body}"
    return await client.complete_structured(GENERAL_PROMPT, prompt, GeneralExtraction)


async def score_urgency(ticket: RawTicket) -> int:
    text = f"{ticket.subject} {ticket.body}".lower()
    if any(w in text for w in ("outage", "prod", "sev1", "blocked", "urgent")):
        return 5
    if any(w in text for w in ("duplicate", "overcharge", "deadline", "asap")):
        return 4
    if any(w in text for w in ("invoice", "access", "permission")):
        return 3
    return 2
