from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from src.schemas import (
    AdjustmentDraftOutput,
    IdempotencyRecord,
    LedgerEntryOutput,
)


class LedgerStoreProtocol(Protocol):
    def get_entry(self, tenant_id: str, invoice_id: str) -> LedgerEntryOutput | None: ...

    def save_adjustment(self, record: AdjustmentDraftOutput) -> None: ...


@dataclass
class ToolDependencies:
    ledger_store: LedgerStoreProtocol
    idempotency_store: dict[str, IdempotencyRecord] = field(default_factory=dict)
    single_call_auto_limit: str = "100.00"
