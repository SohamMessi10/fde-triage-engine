from __future__ import annotations

from decimal import Decimal

import pytest

from src.dependencies import ToolDependencies
from src.schemas import CurrencyCode, LedgerEntryOutput
from src.tools import InMemoryLedgerStore, LedgerNotFoundError, fetch_ledger_entry


def _seeded_deps() -> ToolDependencies:
    entries = [
        LedgerEntryOutput(
            tenant_id="ten_acme_01",
            invoice_id="INV-2026-1001",
            billed_amount=Decimal("450.00"),
            currency=CurrencyCode.USD,
            status="open",
        )
    ]
    return ToolDependencies(ledger_store=InMemoryLedgerStore(entries))


def test_fetch_ledger_entry_returns_matching_record() -> None:
    deps = _seeded_deps()
    entry = fetch_ledger_entry({"tenant_id": "ten_acme_01", "invoice_id": "INV-2026-1001"}, deps)
    assert entry.invoice_id == "INV-2026-1001"
    assert entry.billed_amount == Decimal("450.00")
    assert entry.currency == CurrencyCode.USD


def test_fetch_ledger_entry_raises_not_found_for_unknown_invoice() -> None:
    deps = _seeded_deps()
    with pytest.raises(LedgerNotFoundError):
        fetch_ledger_entry({"tenant_id": "ten_acme_01", "invoice_id": "INV-2026-9999"}, deps)
