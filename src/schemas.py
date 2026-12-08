from __future__ import annotations

from decimal import Decimal
from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class CurrencyCode(str, Enum):
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"


MoneyAmount = Annotated[
    Decimal,
    Field(gt=Decimal("0.00"), le=Decimal("50000.00"), max_digits=10, decimal_places=2),
]
InvoiceId = Annotated[str, Field(pattern=r"^INV-\d{4}-\d{4}$")]
TenantId = Annotated[str, Field(pattern=r"^ten_[a-z0-9_]{3,32}$")]
IdempotencyKey = Annotated[str, Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")]


class LedgerLookupInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: TenantId
    invoice_id: InvoiceId


class LedgerEntryOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: TenantId
    invoice_id: InvoiceId
    billed_amount: MoneyAmount
    currency: CurrencyCode
    status: Literal["open", "settled", "disputed"]


class AdjustmentDraftInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idempotency_key: IdempotencyKey
    tenant_id: TenantId
    invoice_id: InvoiceId
    adjustment_amount: MoneyAmount
    currency: CurrencyCode
    reason: str = Field(..., min_length=5, max_length=256)


class AdjustmentDraftOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    adjustment_id: str
    idempotency_key: IdempotencyKey
    tenant_id: TenantId
    invoice_id: InvoiceId
    adjustment_amount: MoneyAmount
    currency: CurrencyCode
    status: Literal["drafted", "pending_approval"]
    replayed_from_cache: bool = False


class IdempotencyRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idempotency_key: IdempotencyKey
    payload_fingerprint: str
    response: AdjustmentDraftOutput
