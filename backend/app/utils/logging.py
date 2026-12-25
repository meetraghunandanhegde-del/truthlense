"""
logging.py — Application logging setup with automatic secret redaction.

Never logs API keys or authorization headers even when URLs or exceptions
include query parameters like ?apiKey=...
"""
from __future__ import annotations

import logging
import re

_SECRET_PATTERNS = [
    (re.compile(r"(apiKey=)[^&\s]+", re.IGNORECASE), r"\1***REDACTED***"),
    (re.compile(r"([?&]key=)[^&\s]+", re.IGNORECASE), r"\1***REDACTED***"),
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]+", re.IGNORECASE), r"\1***REDACTED***"),
    (re.compile(r"(tvly-)[A-Za-z0-9_\-]+"), r"\1***REDACTED***"),
    (re.compile(r"(AIza)[A-Za-z0-9_\-]+"), r"\1***REDACTED***"),
]


def redact_secrets(text: str) -> str:
    """Mask known API key patterns inside log messages."""
    result = text
    for pattern, repl in _SECRET_PATTERNS:
        result = pattern.sub(repl, result)
    return result


class SecretRedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_secrets(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    redact_secrets(a) if isinstance(a, str) else a for a in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    k: redact_secrets(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
        return True


def configure_logging(level: int = logging.INFO) -> None:
    """Configure root logger with secret redaction filter."""
    root = logging.getLogger()
    if not root.handlers:
        logging.basicConfig(
            level=level,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )
    redactor = SecretRedactingFilter()
    for handler in root.handlers:
        if not any(isinstance(f, SecretRedactingFilter) for f in handler.filters):
            handler.addFilter(redactor)
