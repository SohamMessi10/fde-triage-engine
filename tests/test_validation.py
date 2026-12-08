from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.schemas import AdjustmentDraftInput
from src.validation import format_validation_diff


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
