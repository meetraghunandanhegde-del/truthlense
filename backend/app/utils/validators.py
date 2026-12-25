from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

_BLOCKED_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}


def _is_blocked_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


def _resolves_to_blocked_ip(hostname: str) -> bool:
    """Resolve DNS and reject domains that resolve to private/loopback/link-local IPs."""
    try:
        infos = socket.getaddrinfo(hostname, None)
    except OSError:
        # Offline environments or unresolvable test domains cannot resolve DNS;
        # real network fetches will still fail safely at connect time.
        return False

    for info in infos:
        sockaddr = info[4]
        if not sockaddr:
            continue
        raw_ip = str(sockaddr[0]).split("%")[0]
        try:
            ip = ipaddress.ip_address(raw_ip)
            if _is_blocked_ip(ip):
                return True
        except ValueError:
            continue
    return False


def is_valid_url(url: str, check_dns: bool = True) -> bool:
    """
    Validate whether the given string is a safe, public HTTP or HTTPS URL.
    Rejects local/loopback/private network hosts and domains resolving to private IPs
    to prevent SSRF during extraction.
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
            if _is_blocked_ip(ip):
                return False
        except ValueError:
            # Domain name (not raw IP); require at least one dot
            if "." not in hostname:
                return False
            if check_dns and _resolves_to_blocked_ip(hostname):
                return False
        return True
    except Exception:
        return False


def resolve_public_ip(url: str) -> str:
    """
    Validate URL safety, resolve DNS once, verify all resolved IPs are public,
    and return the pinned public IP address to connect to directly.
    Raises ValueError if the URL is invalid, unresolvable, or resolves to a restricted IP.
    """
    if not is_valid_url(url, check_dns=False):
        raise ValueError("Invalid web address. Please provide a full URL starting with http:// or https://")

    hostname = (urlparse(url.strip()).hostname or "").lower()
    try:
        ip = ipaddress.ip_address(hostname)
        if _is_blocked_ip(ip):
            raise ValueError("Restricted IP address is not allowed.")
        return str(ip)
    except ValueError as exc:
        if "Restricted" in str(exc):
            raise

    try:
        infos = socket.getaddrinfo(hostname, None)
    except OSError as exc:
        raise ValueError(f"Could not resolve host '{hostname}'.") from exc

    public_ips: list[str] = []
    for info in infos:
        sockaddr = info[4]
        if not sockaddr:
            continue
        raw_ip = str(sockaddr[0]).split("%")[0]
        try:
            ip = ipaddress.ip_address(raw_ip)
        except ValueError:
            continue
        if _is_blocked_ip(ip):
            raise ValueError(f"Host '{hostname}' resolved to a restricted network address.")
        public_ips.append(str(ip))

    if not public_ips:
        raise ValueError(f"No public IP addresses found for '{hostname}'.")

    return public_ips[0]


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
