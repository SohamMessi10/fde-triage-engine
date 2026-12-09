from __future__ import annotations

import asyncio
import json
import subprocess
import sys

import pytest
from pydantic import ValidationError

from src.config import Settings, StructuredLLMClient
from src.models import RawTicket, TicketCategory
from src.pipeline import process_ticket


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
async def test_pipeline_parallel_worker_ordering() -> None:
    tickets = [
        RawTicket(ticket_id="T-1", sender="a@b.com", subject="INV-2026-0001", body="Overcharge $50"),
        RawTicket(ticket_id="T-2", sender="a@b.com", subject="SSO role", body="Need read access"),
        RawTicket(ticket_id="T-3", sender="a@b.com", subject="SLA policy", body="Standard hours?"),
    ]
    client = _mock_client()
    results = await asyncio.gather(*(process_ticket(t, client) for t in tickets))

    assert [r.ticket_id for r in results] == ["T-1", "T-2", "T-3"]
    assert [r.routing.category for r in results] == [
        TicketCategory.BILLING_DISCREPANCY,
        TicketCategory.ACCESS_REQUEST,
        TicketCategory.GENERAL_INQUIRY,
    ]
    assert all(r.worker_errors == [] for r in results)


@pytest.mark.asyncio
async def test_pipeline_isolates_partial_worker_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    async def broken_policy_worker(_ticket: RawTicket) -> list[str]:
        raise RuntimeError("policy lookup timed out")

    monkeypatch.setattr("src.pipeline.extract_policy_clauses", broken_policy_worker)

    ticket = RawTicket(
        ticket_id="T-302",
        sender="fin@acme.com",
        subject="INV-2026-0077",
        body="Duplicate charge of $95.00 USD",
    )
    result = await process_ticket(ticket, _mock_client())

    assert result.extraction is not None
    assert result.policy_clauses == []
    assert result.worker_errors == ["policy_extractor: policy lookup timed out"]


def test_raw_ticket_rejects_empty_or_whitespace_fields() -> None:
    with pytest.raises(ValidationError):
        RawTicket(ticket_id="T-303", sender="a@b.com", subject="   ", body="Valid body")

    with pytest.raises(ValidationError):
        RawTicket(ticket_id="T-304", sender="a@b.com", subject="Valid subject", body="\n\t  ")


def test_cli_smoke_test_exits_zero() -> None:
    payload = json.dumps(
        {
            "ticket_id": "T-305",
            "sender": "fin@acme.com",
            "subject": "INV-2026-0500",
            "body": "Overcharge of $125.00 USD",
        }
    )
    proc = subprocess.run(
        [sys.executable, "-m", "src.cli", "--ticket", payload],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    parsed = json.loads(proc.stdout)
    assert parsed["routing"]["category"] == "billing_discrepancy"
