from __future__ import annotations

import pytest
from src.config import Settings, StructuredLLMClient
from src.models import RawTicket, TicketCategory
from src.router import classify_ticket, deterministic_prefilter


def _mock_client() -> StructuredLLMClient:
    return StructuredLLMClient(
        Settings(
            api_key=None,
            base_url="https://api.openai.com/v1",
            model_name="gpt-4o-mini",
            confidence_threshold=0.75,
            timeout_seconds=5.0,
            mock_mode=True,
        )
    )


def test_deterministic_prefilter_routes_invoice_id() -> None:
    ticket = RawTicket(
        ticket_id="T-101",
        sender="fin@acme.com",
        subject="Dispute on INV-2026-0042",
        body="Please review this line item.",
    )
    decision = deterministic_prefilter(ticket)
    assert decision is not None
    assert decision.category == TicketCategory.BILLING_DISCREPANCY
    assert decision.route_source == "deterministic"
    assert decision.confidence == 1.0


def test_deterministic_prefilter_routes_iam_keyword() -> None:
    ticket = RawTicket(
        ticket_id="T-102",
        sender="eng@acme.com",
        subject="Okta SSO provisioning",
        body="Need onboarding role configured.",
    )
    decision = deterministic_prefilter(ticket)
    assert decision is not None
    assert decision.category == TicketCategory.ACCESS_REQUEST
    assert decision.route_source == "deterministic"
