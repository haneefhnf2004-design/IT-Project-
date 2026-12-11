"""Small logging boundary for diagnostics that must not echo user payloads."""
from __future__ import annotations

import logging

from security import redact


logger = logging.getLogger("nexora.safe")


def user_input_summary(label: str, value) -> str:
    """Return useful metadata without including user content."""
    text = "" if value is None else str(value)
    return f"{label} length={len(text)}"


def safe_detail(value) -> str:
    """Redact known secret patterns before logging structured diagnostics."""
    return str(redact(value))[:300]


def exception_summary(label: str, exc: BaseException) -> str:
    """Avoid provider exception text, which can contain request/credential data."""
    return f"{label} failed ({type(exc).__name__})"
