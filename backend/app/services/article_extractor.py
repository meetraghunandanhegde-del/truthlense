from __future__ import annotations

import ipaddress
from datetime import datetime
from typing import Any, Dict
from urllib.parse import urljoin, urlparse

import httpcore
import httpx
import trafilatura

from app.utils.validators import _is_blocked_ip, resolve_public_ip, validate_article_text

_MAX_REDIRECTS = 5
_MAX_HTML_BYTES = 2_000_000
_FETCH_HEADERS = {
    "User-Agent": "TruthLensBot/1.0 (+https://github.com/meetraghunandanhegde-del/truthlense)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


class ExtractionError(Exception):
    """Raised when an article cannot be extracted from a URL."""
    pass


class _PinnedDNSBackend(httpcore.SyncBackend):
    """Network backend that connects strictly to pre-validated pinned IPs (prevents DNS rebinding)."""

    def __init__(self, pinned_hosts: dict[str, str]) -> None:
        super().__init__()
        self._pinned_hosts = pinned_hosts

    def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: Any = None,
    ) -> httpcore.NetworkStream:
        pinned_ip = self._pinned_hosts.get(host.lower())
        if not pinned_ip:
            raise httpcore.ConnectError(f"Unvalidated host blocked: {host}")
        try:
            if _is_blocked_ip(ipaddress.ip_address(pinned_ip)):
                raise httpcore.ConnectError(f"Restricted IP blocked: {pinned_ip}")
        except ValueError as exc:
            raise httpcore.ConnectError(f"Invalid pinned IP: {pinned_ip}") from exc

        return super().connect_tcp(
            pinned_ip,
            port,
            timeout=timeout,
            local_address=local_address,
            socket_options=socket_options,
        )


def _pin_url_ip(url: str, pinned_hosts: dict[str, str]) -> None:
    """Validate URL, resolve DNS once, verify public IP, and pin host -> IP."""
    try:
        pinned_ip = resolve_public_ip(url)
    except ValueError as exc:
        raise ExtractionError(
            "Blocked redirect to a restricted or invalid address. "
            "Only public http:// or https:// web pages are permitted."
        ) from exc
    hostname = (urlparse(url.strip()).hostname or "").lower()
    pinned_hosts[hostname] = pinned_ip


def _safe_fetch_html(url: str) -> tuple[str, str]:
    """Fetch public HTML while pinning validated IPs and checking every redirect target."""
    pinned_hosts: dict[str, str] = {}
    current_url = url.strip()
    _pin_url_ip(current_url, pinned_hosts)

    transport = httpx.HTTPTransport()
    transport._pool._network_backend = _PinnedDNSBackend(pinned_hosts)

    with httpx.Client(
        timeout=15.0,
        follow_redirects=False,
        headers=_FETCH_HEADERS,
        transport=transport,
    ) as client:
        for _ in range(_MAX_REDIRECTS + 1):
            response = client.get(current_url)
            if response.is_redirect or response.status_code in (301, 302, 303, 307, 308):
                location = (response.headers.get("location") or "").strip()
                if not location:
                    raise ExtractionError("The URL returned an empty redirect target.")
                next_url = urljoin(current_url, location)
                _pin_url_ip(next_url, pinned_hosts)
                current_url = next_url
                continue

            if response.status_code >= 400:
                domain = urlparse(current_url).netloc.lower()
                raise ExtractionError(
                    f"Could not reach or retrieve content from '{domain}' (HTTP {response.status_code}). "
                    "The site may block automated access or require a subscription. "
                    "You can still copy and paste the article text directly using the 'Paste Text' tab."
                )

            return response.text[:_MAX_HTML_BYTES], current_url

    raise ExtractionError("Too many redirects while trying to fetch the article URL.")


def extract_from_url(url: str, max_chars: int = 50_000) -> Dict[str, Any]:
    """
    Extract article content and metadata from a URL using Trafilatura.
    Never bypasses logins, paywalls, or bot gates, validates redirect hops,
    and connects directly to the exact validated IP to prevent DNS rebinding.
    Returns clean dictionary of article properties or raises ExtractionError.
    """
    try:
        initial_domain = urlparse(url).netloc.lower()
        if initial_domain.startswith("www."):
            initial_domain = initial_domain[4:]

        try:
            downloaded, final_url = _safe_fetch_html(url)
        except ExtractionError:
            raise
        except httpx.HTTPError:
            raise ExtractionError(
                f"Could not reach or retrieve content from '{initial_domain}'. "
                "The site may be down, slow to respond, or blocking automated access. "
                "You can still copy and paste the article text directly using the 'Paste Text' tab."
            )

        domain = urlparse(final_url).netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]

        if not downloaded or not downloaded.strip():
            raise ExtractionError(
                f"Could not reach or retrieve content from '{domain}'. "
                "The site may be down, slow to respond, or blocking automated access. "
                "You can still copy and paste the article text directly using the 'Paste Text' tab."
            )

        # Extract text content
        extracted_text = trafilatura.extract(
            downloaded,
            include_comments=False,
            include_tables=False,
            no_fallback=False,
        )

        valid, err_msg = validate_article_text(extracted_text or "", min_chars=50, max_chars=max_chars)
        if not valid:
            raise ExtractionError(
                f"Unable to extract readable article text from '{domain}'. "
                "This often occurs if the article is behind a paywall, subscription login, "
                "or rendered exclusively with client-side JavaScript. "
                "Please copy and paste the text into the 'Paste Text' tab to verify it."
            )

        # Extract metadata
        meta = trafilatura.extract_metadata(downloaded)
        title = (meta.title if meta and meta.title else "").strip()
        if not title:
            first_line = extracted_text.split("\n")[0].strip()
            title = first_line[:120] if len(first_line) > 10 else f"Article from {domain}"

        author = meta.author if meta and meta.author else None
        sitename = (meta.sitename if meta and meta.sitename else "").strip() or domain

        published_at = None
        if meta and meta.date:
            try:
                published_at = datetime.fromisoformat(meta.date)
            except Exception:
                published_at = None

        return {
            "title": title[:500],
            "content": extracted_text[:max_chars],
            "source_name": sitename[:200],
            "source_domain": domain[:200],
            "author": author[:300] if author else None,
            "published_at": published_at,
            "url": final_url,
            "input_method": "url",
        }

    except ExtractionError:
        raise
    except Exception as exc:
        raise ExtractionError(
            f"An unexpected error occurred while extracting the article: {str(exc)}. "
            "Please try pasting the article text directly."
        )
