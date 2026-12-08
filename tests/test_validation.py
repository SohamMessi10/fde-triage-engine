from __future__ import annotations

from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.dependencies import ToolDependencies
from src.schemas import AdjustmentDraftInput, CurrencyCode, LedgerEntryOutput
from src.tools import InMemoryLedgerStore, draft_adjustment
from src.validation import (
    SchemaRetryExhaustedError,
    execute_with_schema_retry,
    format_validation_diff,
)


def test_format_validation_diff_highlights_field_paths_without_traceback() -> None:
    with pytest.raises(ValidationError) as exc_info:
        AdjustmentDraftInput.model_validate(
            {
                "idempotency_key": "short",
                "tenant_id": "bad_tenant",
                "invoice_id": "BAD-123",
                "adjustment_amount": "-10.00",
                "currency": "USD",
                "reason": "Valid reason string",
            }
        )
    diff = format_validation_diff(exc_info.value)
    assert "Traceback" not in diff
    assert "field 'idempotency_key'" in diff
    assert "field 'tenant_id'" in diff
    assert "field 'invoice_id'" in diff
    assert "field 'adjustment_amount'" in diff


@pytest.mark.asyncio
async def test_retry_wrapper_recovers_when_model_fixes_field_on_attempt_2() -> None:
    store = InMemoryLedgerStore(
        [
            LedgerEntryOutput(
                tenant_id="ten_acme_01",
                invoice_id="INV-2026-1001",
                billed_amount=Decimal("450.00"),
                currency=CurrencyCode.USD,
                status="open",
            )
        ]
    )
    deps = ToolDependencies(ledger_store=store)

    bad_payload = {
        "idempotency_key": "idem-key-2001",
        "tenant_id": "ten_acme_01",
        "invoice_id": "INV-2026-1001",
        "adjustment_amount": "-40.00",
        "currency": "USD",
        "reason": "Overcharge correction",
    }

    async def repair_fn(payload: dict, diff: str, attempt: int) -> dict:
        assert attempt == 1
        assert "adjustment_amount" in diff
        return {**payload, "adjustment_amount": "40.00"}

    output, attempts = await execute_with_schema_retry(
        bad_payload, lambda p: draft_adjustment(p, deps), repair_fn, max_retries=3
    )
    assert attempts == 2
    assert output.adjustment_amount == Decimal("40.00")


@pytest.mark.asyncio
async def test_retry_wrapper_aborts_cleanly_after_max_retries_exhaustion() -> None:
    calls = 0

    async def stubborn_repair(payload: dict, _diff: str, _attempt: int) -> dict:
        nonlocal calls
        calls += 1
        return payload

    bad_payload = {
        "idempotency_key": "idem-key-2002",
        "tenant_id": "ten_acme_01",
        "invoice_id": "INVALID-ID",
        "adjustment_amount": "40.00",
        "currency": "USD",
        "reason": "Unrepaired malformed invoice ID",
    }

    with pytest.raises(SchemaRetryExhaustedError) as exc_info:
        await execute_with_schema_retry(
            bad_payload,
            AdjustmentDraftInput.model_validate,
            stubborn_repair,
            max_retries=3,
        )
    assert exc_info.value.attempts == 3
    assert calls == 2
    assert "invoice_id" in exc_info.value.last_diff
