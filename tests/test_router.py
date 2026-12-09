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


@pytest.mark.asyncio
async def test_classify_ticket_llm_billing() -> None:
    ticket = RawTicket(
        ticket_id="T-103",
        sender="ap@acme.com",
        subject="Duplicate card charge",
        body="We were billed twice for $150.00 yesterday.",
    )
    assert deterministic_prefilter(ticket) is None
    decision = await classify_ticket(ticket, _mock_client())
    assert decision.category == TicketCategory.BILLING_DISCREPANCY
    assert decision.route_source == "llm"
    assert decision.confidence >= 0.75


@pytest.mark.asyncio
async def test_classify_ticket_llm_access() -> None:
    ticket = RawTicket(
        ticket_id="T-104",
        sender="analyst@acme.com",
        subject="Analytics onboarding",
        body="Please grant read permission to the reporting database.",
    )
    assert deterministic_prefilter(ticket) is None
    decision = await classify_ticket(ticket, _mock_client())
    assert decision.category == TicketCategory.ACCESS_REQUEST
    assert decision.route_source == "llm"


@pytest.mark.asyncio
async def test_classify_ticket_llm_access() -> None:
    ticket = RawTicket(
        ticket_id="T-104",
        sender="analyst@acme.com",
        subject="Analytics onboarding",
        body="Please grant read permission to the reporting database.",
    )
    assert deterministic_prefilter(ticket) is None
    decision = await classify_ticket(ticket, _mock_client())
    assert decision.category == TicketCategory.ACCESS_REQUEST
    assert decision.route_source == "llm"


@pytest.mark.asyncio
async def test_classify_ticket_llm_general() -> None:
    ticket = RawTicket(
        ticket_id="T-105",
        sender="ops@acme.com",
        subject="Weekend operating schedule",
        body="What are your standard support operating hours next month?",
    )
    decision = await classify_ticket(ticket, _mock_client())
    assert decision.category == TicketCategory.GENERAL_INQUIRY
    assert decision.route_source == "llm"


@pytest.mark.asyncio
async def test_classify_ticket_low_confidence_fallback() -> None:
    ticket = RawTicket(
        ticket_id="T-106",
        sender="user@acme.com",
        subject="Help",
        body="This request is ambiguous and lacks context.",
    )
    decision = await classify_ticket(ticket, _mock_client())
    assert decision.category == TicketCategory.MANUAL_TRIAGE
    assert decision.route_source == "fallback"
    assert decision.confidence < 0.75
