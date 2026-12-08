from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import TypeVar

from pydantic import ValidationError

R = TypeVar("R")


def format_validation_diff(exc: ValidationError) -> str:
    lines: list[str] = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", ())) or "<root>"
        msg = err.get("msg", "Invalid value")
        err_type = err.get("type", "value_error")
        lines.append(f"- field '{loc}': {msg} (code={err_type})")
    return "\n".join(lines)


class SchemaRetryExhaustedError(Exception):
    """Raised when structured tool payload validation fails after max_retries."""

    def __init__(self, attempts: int, last_diff: str) -> None:
        self.attempts = attempts
        self.last_diff = last_diff
        super().__init__(f"Schema validation failed after {attempts} attempts:\n{last_diff}")


async def execute_with_schema_retry(
    initial_payload: dict,
    tool_fn: Callable[[dict], R],
    repair_fn: Callable[[dict, str, int], Awaitable[dict]],
    max_retries: int = 3,
) -> tuple[R, int]:
    payload = initial_payload
    for attempt in range(1, max_retries + 1):
        try:
            return tool_fn(payload), attempt
        except ValidationError as exc:
            diff = format_validation_diff(exc)
            if attempt >= max_retries:
                raise SchemaRetryExhaustedError(attempt, diff) from exc
            payload = await repair_fn(payload, diff, attempt)
    raise AssertionError("Unreachable")
