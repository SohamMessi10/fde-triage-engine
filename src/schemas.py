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
