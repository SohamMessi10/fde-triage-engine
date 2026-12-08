from __future__ import annotations

from enum import Enum
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class TicketCategory(str, Enum):
    BILLING_DISCREPANCY = "billing_discrepancy"
    ACCESS_REQUEST = "access_request"
    GENERAL_INQUIRY = "general_inquiry"
    MANUAL_TRIAGE = "manual_triage"


class RawTicket(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    ticket_id: str = Field(..., min_length=2, max_length=64)
    sender: str = Field(..., min_length=3, max_length=128)
    subject: str = Field(..., min_length=1, max_length=256)
    body: str = Field(..., min_length=1, max_length=16000)

    @field_validator("subject", "body")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Field must contain non-whitespace characters")
        return value
