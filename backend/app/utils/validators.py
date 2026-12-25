from __future__ import annotations

import ipaddress
from urllib.parse import urlparse

_BLOCKED_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}


def is_valid_url(url: str) -> bool:
    """
    Validate whether the given string is a safe, public HTTP or HTTPS URL.
    Rejects local/loopback/private network hosts to prevent SSRF during extraction.
    """
    if not url or not isinstance(url, str):
        return False
    url = url.strip()
    if len(url) > 2048:
        return False
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            return False
        hostname = (parsed.hostname or "").lower()
        if not hostname or hostname in _BLOCKED_HOSTS or hostname.endswith(".local"):
            return False
        try:
            ip = ipaddress.ip_address(hostname)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False
        except ValueError:
            # Domain name (not raw IP); require at least one dot
            if "." not in hostname:
                return False
        return True
    except Exception:
        return False


def validate_article_text(
    content: str,
    min_chars: int = 50,
    max_chars: int = 50_000,
) -> tuple[bool, str]:
    """Validate article text length and basic non-empty content."""
    if not content or not isinstance(content, str):
        return False, "Article content cannot be empty."

    cleaned = content.strip()
    if len(cleaned) < min_chars:
        return (
            False,
            f"Article content is too short (minimum {min_chars} characters). Please provide more context.",
        )

    if len(cleaned) > max_chars:
        return (
            False,
            f"Article content exceeds maximum supported length ({max_chars:,} characters).",
        )

    return True, ""
