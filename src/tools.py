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


def fetch_ledger_entry(raw_args: dict, deps: ToolDependencies) -> LedgerEntryOutput:
    parsed = LedgerLookupInput.model_validate(raw_args)
    entry = deps.ledger_store.get_entry(parsed.tenant_id, parsed.invoice_id)
    if entry is None:
        raise LedgerNotFoundError(
            f"Invoice {parsed.invoice_id} not found for tenant {parsed.tenant_id}"
        )
    return entry


def _fingerprint_payload(payload: AdjustmentDraftInput) -> str:
    canonical = payload.model_dump_json(exclude={"idempotency_key"})
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def check_idempotency(
    payload: AdjustmentDraftInput, deps: ToolDependencies
) -> AdjustmentDraftOutput | None:
    existing = deps.idempotency_store.get(payload.idempotency_key)
    if existing is None:
        return None
    fingerprint = _fingerprint_payload(payload)
    if existing.payload_fingerprint != fingerprint:
        raise IdempotencyConflictError(
            f"Idempotency key '{payload.idempotency_key}' already bound to a different payload"
        )
    return existing.response.model_copy(update={"replayed_from_cache": True})


def draft_adjustment(raw_args: dict, deps: ToolDependencies) -> AdjustmentDraftOutput:
    parsed = AdjustmentDraftInput.model_validate(raw_args)
    if cached := check_idempotency(parsed, deps):
        return cached

    entry = deps.ledger_store.get_entry(parsed.tenant_id, parsed.invoice_id)
    if entry is None:
        raise LedgerNotFoundError(
            f"Cannot draft adjustment: {parsed.invoice_id} missing for {parsed.tenant_id}"
        )

    limit = Decimal(deps.single_call_auto_limit)
    status = "pending_approval" if parsed.adjustment_amount > limit else "drafted"
    digest = hashlib.sha1(parsed.idempotency_key.encode("utf-8")).hexdigest()[:8].upper()
    adj_id = f"ADJ-{digest}"

    output = AdjustmentDraftOutput(
        adjustment_id=adj_id,
        idempotency_key=parsed.idempotency_key,
        tenant_id=parsed.tenant_id,
        invoice_id=parsed.invoice_id,
        adjustment_amount=parsed.adjustment_amount,
        currency=parsed.currency,
        status=status,
        replayed_from_cache=False,
    )
    deps.ledger_store.save_adjustment(output)
    deps.idempotency_store[parsed.idempotency_key] = IdempotencyRecord(
        idempotency_key=parsed.idempotency_key,
        payload_fingerprint=_fingerprint_payload(parsed),
        response=output,
    )
    return output


def draft_adjustment(raw_args: dict, deps: ToolDependencies) -> AdjustmentDraftOutput:
    parsed = AdjustmentDraftInput.model_validate(raw_args)
    if cached := check_idempotency(parsed, deps):
        return cached

    entry = deps.ledger_store.get_entry(parsed.tenant_id, parsed.invoice_id)
    if entry is None:
        raise LedgerNotFoundError(
            f"Cannot draft adjustment: {parsed.invoice_id} missing for {parsed.tenant_id}"
        )

    limit = Decimal(deps.single_call_auto_limit)
    status = "pending_approval" if parsed.adjustment_amount > limit else "drafted"
    digest = hashlib.sha1(parsed.idempotency_key.encode("utf-8")).hexdigest()[:8].upper()
    adj_id = f"ADJ-{digest}"

    output = AdjustmentDraftOutput(
        adjustment_id=adj_id,
        idempotency_key=parsed.idempotency_key,
        tenant_id=parsed.tenant_id,
        invoice_id=parsed.invoice_id,
        adjustment_amount=parsed.adjustment_amount,
        currency=parsed.currency,
        status=status,
        replayed_from_cache=False,
    )
    deps.ledger_store.save_adjustment(output)
    deps.idempotency_store[parsed.idempotency_key] = IdempotencyRecord(
        idempotency_key=parsed.idempotency_key,
        payload_fingerprint=_fingerprint_payload(parsed),
        response=output,
    )
    return output
