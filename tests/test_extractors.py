from __future__ import annotations

import pytest

from src.config import Settings, StructuredLLMClient
from src.extractors import extract_access, extract_billing, extract_general, score_urgency
from src.models import RawTicket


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


@pytest.mark.asyncio
async def test_extract_billing_parses_invoice_amount_and_currency() -> None:
    ticket = RawTicket(
        ticket_id="T-201",
        sender="billing@acme.com",
        subject="INV-2026-8812 overbilled",
        body="Charged 320.50 EUR twice on our monthly statement.",
    )
    extracted = await extract_billing(ticket, _mock_client())
    assert extracted.invoice_id == "INV-2026-8812"
    assert extracted.disputed_amount == 320.50
    assert extracted.currency == "EUR"
    assert extracted.discrepancy_type == "duplicate"


@pytest.mark.asyncio
async def test_extract_access_parses_system_and_role() -> None:
    ticket = RawTicket(
        ticket_id="T-202",
        sender="sre@acme.com",
        subject="Warehouse DB elevation",
        body="Need admin role on prod warehouse_db for migration.",
    )
    extracted = await extract_access(ticket, _mock_client())
    assert extracted.target_system == "warehouse_db"
    assert extracted.requested_role == "admin"
    assert extracted.environment == "prod"


@pytest.mark.asyncio
async def test_extract_general_and_urgency_scoring() -> None:
    ticket = RawTicket(
        ticket_id="T-203",
        sender="ops@acme.com",
        subject="Account export policy",
        body="How do we export account audit logs?",
    )
    extracted = await extract_general(ticket, _mock_client())
    urgency = await score_urgency(ticket)
    assert extracted.topic == "policy_and_operations"
    assert extracted.requires_account_lookup is True
    assert urgency == 2
