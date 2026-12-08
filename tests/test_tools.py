from __future__ import annotations

from decimal import Decimal

import pytest

from src.dependencies import ToolDependencies
from src.schemas import CurrencyCode, LedgerEntryOutput
from src.tools import (
    IdempotencyConflictError,
    InMemoryLedgerStore,
    LedgerNotFoundError,
    draft_adjustment,
    fetch_ledger_entry,
)


def _seeded_deps() -> tuple[ToolDependencies, InMemoryLedgerStore]:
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
    return ToolDependencies(ledger_store=store), store


def test_fetch_ledger_entry_returns_matching_record() -> None:
    deps, _ = _seeded_deps()
    entry = fetch_ledger_entry({"tenant_id": "ten_acme_01", "invoice_id": "INV-2026-1001"}, deps)
    assert entry.invoice_id == "INV-2026-1001"
    assert entry.billed_amount == Decimal("450.00")
    assert entry.currency == CurrencyCode.USD


def test_fetch_ledger_entry_raises_not_found_for_unknown_invoice() -> None:
    deps, _ = _seeded_deps()
    with pytest.raises(LedgerNotFoundError):
        fetch_ledger_entry({"tenant_id": "ten_acme_01", "invoice_id": "INV-2026-9999"}, deps)


def test_draft_adjustment_persists_new_adjustment_on_first_call() -> None:
    deps, store = _seeded_deps()
    result = draft_adjustment(
        {
            "idempotency_key": "idem-key-1001",
            "tenant_id": "ten_acme_01",
            "invoice_id": "INV-2026-1001",
            "adjustment_amount": "75.00",
            "currency": "USD",
            "reason": "Contracted tier discount credit",
        },
        deps,
    )
    assert result.status == "drafted"
    assert result.replayed_from_cache is False
    assert len(store.adjustments) == 1


def test_duplicate_idempotency_key_returns_cached_without_double_write() -> None:
    deps, store = _seeded_deps()
    payload = {
        "idempotency_key": "idem-key-1002",
        "tenant_id": "ten_acme_01",
        "invoice_id": "INV-2026-1001",
        "adjustment_amount": "50.00",
        "currency": "USD",
        "reason": "Duplicate seat charge",
    }
    first = draft_adjustment(payload, deps)
    second = draft_adjustment(payload, deps)

    assert first.adjustment_id == second.adjustment_id
    assert first.replayed_from_cache is False
    assert second.replayed_from_cache is True
    assert len(store.adjustments) == 1


def test_conflicting_payload_with_reused_idempotency_key_raises_conflict() -> None:
    deps, store = _seeded_deps()
    draft_adjustment(
        {
            "idempotency_key": "idem-key-1003",
            "tenant_id": "ten_acme_01",
            "invoice_id": "INV-2026-1001",
            "adjustment_amount": "50.00",
            "currency": "USD",
            "reason": "Initial adjustment amount",
        },
        deps,
    )
    with pytest.raises(IdempotencyConflictError):
        draft_adjustment(
            {
                "idempotency_key": "idem-key-1003",
                "tenant_id": "ten_acme_01",
                "invoice_id": "INV-2026-1001",
                "adjustment_amount": "90.00",
                "currency": "USD",
                "reason": "Mutated amount under same key",
            },
            deps,
        )
    assert len(store.adjustments) == 1
