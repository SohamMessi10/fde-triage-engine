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


class RoutingDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: TicketCategory
    confidence: float = Field(..., ge=0.0, le=1.0)
    route_source: Literal["deterministic", "llm", "fallback"]
    rationale: str = Field(..., min_length=3, max_length=512)


class BillingExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    invoice_id: str | None = None
    disputed_amount: float | None = Field(default=None, ge=0.0)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    discrepancy_type: Literal["overcharge", "duplicate", "missing_credit", "unknown"] = "unknown"


class AccessExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_system: str = Field(..., min_length=1)
    requested_role: Literal["read", "write", "admin", "unknown"] = "unknown"
    environment: Literal["prod", "staging", "dev", "unknown"] = "unknown"


class GeneralExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: str = Field(..., min_length=1)
    summary: str = Field(..., min_length=3, max_length=512)
    requires_account_lookup: bool = False


class TriageResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_id: str
    routing: RoutingDecision
    extraction: BillingExtraction | AccessExtraction | GeneralExtraction | None = None
    policy_clauses: list[str] = Field(default_factory=list)
    urgency_score: int = Field(..., ge=1, le=5)
    worker_errors: list[str] = Field(default_factory=list)
    latency_ms: float = Field(..., ge=0.0)
    total_tokens: int = Field(default=0, ge=0)
