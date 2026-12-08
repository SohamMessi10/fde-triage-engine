from __future__ import annotations

import hashlib
import json
from decimal import Decimal
from pathlib import Path

from src.dependencies import ToolDependencies
from src.schemas import (
    AdjustmentDraftInput,
    AdjustmentDraftOutput,
    IdempotencyRecord,
    LedgerEntryOutput,
    LedgerLookupInput,
)


class ToolExecutionError(Exception):
    """Base error raised by enterprise tool boundaries."""


class LedgerNotFoundError(ToolExecutionError):
    """Raised when an invoice does not exist for the requested tenant."""


class IdempotencyConflictError(ToolExecutionError):
    """Raised when an idempotency key is reused with different arguments."""


class InMemoryLedgerStore:
    def __init__(self, entries: list[LedgerEntryOutput] | None = None) -> None:
        self._entries: dict[tuple[str, str], LedgerEntryOutput] = {}
        self.adjustments: list[AdjustmentDraftOutput] = []
        for entry in entries or []:
            self._entries[(entry.tenant_id, entry.invoice_id)] = entry

    @classmethod
    def from_json_file(cls, path: str | Path) -> InMemoryLedgerStore:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls([LedgerEntryOutput.model_validate(item) for item in raw])

    def get_entry(self, tenant_id: str, invoice_id: str) -> LedgerEntryOutput | None:
        return self._entries.get((tenant_id, invoice_id))

    def save_adjustment(self, record: AdjustmentDraftOutput) -> None:
        self.adjustments.append(record)
