from __future__ import annotations

from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.schemas import AdjustmentDraftInput


@pytest.mark.parametrize("bad_amount", [Decimal("0.00"), Decimal("-0.01"), Decimal("-250.00")])
def test_reject_zero_or_negative_adjustment_amount(bad_amount: Decimal) -> None:
    with pytest.raises(ValidationError) as exc_info:
        AdjustmentDraftInput(
            idempotency_key="idem-key-0001",
            tenant_id="ten_acme_01",
            invoice_id="INV-2026-1001",
            adjustment_amount=bad_amount,
            currency="USD",
            reason="Invalid zero or negative adjustment",
        )
    assert "adjustment_amount" in str(exc_info.value)


def test_reject_adjustment_amount_above_ceiling() -> None:
    with pytest.raises(ValidationError) as exc_info:
        AdjustmentDraftInput(
            idempotency_key="idem-key-0002",
            tenant_id="ten_acme_01",
            invoice_id="INV-2026-1001",
            adjustment_amount=Decimal("50000.01"),
            currency="USD",
            reason="Exceeds maximum single-call adjustment ceiling",
        )
    assert "adjustment_amount" in str(exc_info.value)


@pytest.mark.parametrize("bad_invoice", ["INV-26-1001", "INVOICE-2026-1001", "INV-2026-12345", ""])
def test_reject_malformed_invoice_id_regex(bad_invoice: str) -> None:
    with pytest.raises(ValidationError) as exc_info:
        AdjustmentDraftInput(
            idempotency_key="idem-key-0003",
            tenant_id="ten_acme_01",
            invoice_id=bad_invoice,
            adjustment_amount=Decimal("25.00"),
            currency="USD",
            reason="Malformed invoice identifier check",
        )
    assert "invoice_id" in str(exc_info.value)


@pytest.mark.parametrize("bad_currency", ["JPY", "CAD", "usd", "DOLLAR"])
def test_reject_unsupported_currency_code(bad_currency: str) -> None:
    with pytest.raises(ValidationError) as exc_info:
        AdjustmentDraftInput(
            idempotency_key="idem-key-0004",
            tenant_id="ten_acme_01",
            invoice_id="INV-2026-1001",
            adjustment_amount=Decimal("25.00"),
            currency=bad_currency,  # type: ignore[arg-type]
            reason="Unsupported currency code check",
        )
    assert "currency" in str(exc_info.value)
