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
