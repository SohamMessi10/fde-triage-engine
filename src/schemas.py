from __future__ import annotations

from decimal import Decimal
from enum import Enum
from typing import Annotated

from pydantic import Field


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
