from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import TypeVar

import httpx
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True)
class Settings:
    api_key: str | None
    base_url: str
    model_name: str
    confidence_threshold: float
    timeout_seconds: float
    mock_mode: bool


def get_settings() -> Settings:
    api_key = os.getenv("OPENAI_API_KEY")
    force_mock = os.getenv("FDE_MOCK_MODE", "").lower() in {"1", "true", "yes"}
    return Settings(
        api_key=api_key,
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        model_name=os.getenv("FDE_MODEL_NAME", "gpt-4o-mini"),
        confidence_threshold=float(os.getenv("FDE_CONFIDENCE_THRESHOLD", "0.75")),
        timeout_seconds=float(os.getenv("FDE_TIMEOUT_SECONDS", "10.0")),
        mock_mode=force_mock or not bool(api_key),
    )


class StructuredLLMClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.tokens_used = 0

    async def complete_structured(
        self, system_prompt: str, user_prompt: str, response_model: type[T]
    ) -> T:
        if self.settings.mock_mode:
            payload, tokens = self._mock_response(user_prompt, response_model)
            self.tokens_used += tokens
            return response_model.model_validate(payload)

        headers = {
            "Authorization": f"Bearer {self.settings.api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": self.settings.model_name,
            "temperature": 0.0,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": response_model.__name__,
                    "schema": response_model.model_json_schema(),
                },
            },
        }
        async with httpx.AsyncClient(timeout=self.settings.timeout_seconds) as client:
            resp = await client.post(
                f"{self.settings.base_url}/chat/completions", headers=headers, json=body
            )
            resp.raise_for_status()
            data = resp.json()

        self.tokens_used += int(data.get("usage", {}).get("total_tokens", 0))
        raw_content = data["choices"][0]["message"]["content"]
        return response_model.model_validate_json(raw_content)

    def _mock_response(self, prompt: str, response_model: type[T]) -> tuple[dict, int]:
        lower = prompt.lower()
        name = response_model.__name__
        approx_tokens = max(40, len(prompt.split()) * 2)

        if name == "RoutingDecision":
            if any(k in lower for k in ("invoice", "charge", "refund", "billing", "$")):
                return {
                    "category": "billing_discrepancy",
                    "confidence": 0.91,
                    "route_source": "llm",
                    "rationale": "Detected billing or payment terminology",
                }, approx_tokens
            if any(k in lower for k in ("access", "permission", "role", "sso", "database")):
                return {
                    "category": "access_request",
                    "confidence": 0.89,
                    "route_source": "llm",
                    "rationale": "Detected system permission request",
                }, approx_tokens
            if "ambiguous" in lower or len(lower.strip()) < 15:
                return {
                    "category": "general_inquiry",
                    "confidence": 0.52,
                    "route_source": "llm",
                    "rationale": "Low signal; requires human review",
                }, approx_tokens
            return {
                "category": "general_inquiry",
                "confidence": 0.86,
                "route_source": "llm",
                "rationale": "Standard operational or policy question",
            }, approx_tokens

        if name == "BillingExtraction":
            inv_match = re.search(r"INV-\d{4}-\d{4}", prompt, re.IGNORECASE)
            cleaned = re.sub(r"INV-\d{4}-\d{4}", "", prompt, flags=re.IGNORECASE)
            amt_match = re.search(
                r"(?:\$\s*([\d,]+(?:\.\d{1,2})?)|([\d,]+(?:\.\d{1,2})?)\s*(?:USD|EUR|GBP))",
                cleaned,
                re.IGNORECASE,
            )
            raw_amt = None
            if amt_match:
                raw_amt = (amt_match.group(1) or amt_match.group(2)).replace(",", "")
            disc = "duplicate" if "duplicate" in lower or "twice" in lower else "overcharge"
            return {
                "invoice_id": inv_match.group(0).upper() if inv_match else None,
                "disputed_amount": float(raw_amt) if raw_amt else None,
                "currency": "EUR" if "eur" in lower else "USD",
                "discrepancy_type": disc,
            }, approx_tokens

        if name == "AccessExtraction":
            env = "prod" if "prod" in lower else ("staging" if "staging" in lower else "unknown")
            role = "admin" if "admin" in lower else ("write" if "write" in lower else "read")
            system = "warehouse_db" if "warehouse" in lower or "db" in lower else "internal_portal"
            return {"target_system": system, "requested_role": role, "environment": env}, approx_tokens

        return {
            "topic": "policy_and_operations",
            "summary": prompt.strip().splitlines()[-1][:140],
            "requires_account_lookup": "account" in lower,
        }, approx_tokens
