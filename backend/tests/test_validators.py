from __future__ import annotations

from app.utils.logging import redact_secrets
from app.utils.validators import is_valid_url, validate_article_text


def test_valid_public_urls():
    assert is_valid_url("https://www.bbc.com/news/science-12345") is True
    assert is_valid_url("http://reuters.com/world/article") is True


def test_rejects_invalid_and_ssrf_urls():
    assert is_valid_url("") is False
    assert is_valid_url("not-a-url") is False
    assert is_valid_url("ftp://example.com/file") is False
    assert is_valid_url("javascript:alert(1)") is False
    assert is_valid_url("http://localhost:8000/secret") is False
    assert is_valid_url("http://127.0.0.1:8080/admin") is False
    assert is_valid_url("http://169.254.169.254/latest/meta-data") is False
    assert is_valid_url("http://10.0.0.5/internal") is False
    assert is_valid_url("https://example.com/" + ("a" * 2050)) is False


def test_validate_article_text_bounds():
    ok_empty, msg_empty = validate_article_text("   ")
    assert ok_empty is False
    assert "too short" in msg_empty.lower() or "empty" in msg_empty.lower()

    ok_none, msg_none = validate_article_text("")
    assert ok_none is False
    assert "empty" in msg_none.lower()

    ok_long, msg_long = validate_article_text("x" * 600, min_chars=50, max_chars=500)
    assert ok_long is False
    assert "maximum" in msg_long.lower()

    ok_good, msg_good = validate_article_text("A" * 120, min_chars=50, max_chars=500)
    assert ok_good is True
    assert msg_good == ""


def test_secret_redaction_in_logs():
    raw = "Request failed for https://newsapi.org/v2/everything?q=ai&apiKey=supersecret123 with Bearer tok_abc.xyz"
    redacted = redact_secrets(raw)
    assert "supersecret123" not in redacted
    assert "tok_abc.xyz" not in redacted
    assert "***REDACTED***" in redacted


def test_rejects_domain_resolving_to_private_ip(monkeypatch):
    import socket

    def fake_getaddrinfo(host, port, *args, **kwargs):
        if host == "rebind.example.com":
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 0))]
        if host == "internal-dns.example.org":
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.8", 0))]
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    assert is_valid_url("https://rebind.example.com/news") is False
    assert is_valid_url("https://internal-dns.example.org/news") is False
    assert is_valid_url("https://public.example.com/news") is True


def test_blocks_redirect_to_private_ip(monkeypatch):
    import socket
    import httpx
    import pytest
    import trafilatura
    from app.services.article_extractor import ExtractionError, extract_from_url

    def fake_getaddrinfo(host, port, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)

    # Simulate trafilatura.fetch_url blindly following a redirect and returning internal HTML
    monkeypatch.setattr(
        trafilatura,
        "fetch_url",
        lambda url: "<html><body><article><p>" + ("Internal metadata secret content. " * 5) + "</p></article></body></html>",
    )

    class RedirectResponse:
        status_code = 302
        is_redirect = True
        headers = {"location": "http://127.0.0.1:8000/api/settings/status"}
        text = ""

    class MockClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def get(self, url, *args, **kwargs):
            if "127.0.0.1" in url:
                raise AssertionError("Extractor followed redirect into loopback IP!")
            return RedirectResponse()

    monkeypatch.setattr(httpx, "Client", MockClient)

    with pytest.raises(ExtractionError, match="(?i)redirect|restricted|blocked|invalid"):
        extract_from_url("https://public-site.example/article")


def test_dns_rebinding_cannot_bypass_validated_ip(monkeypatch):
    import socket
    import pytest
    from app.services.article_extractor import ExtractionError, extract_from_url

    dns_calls = {"count": 0}
    connected_targets: list[str] = []

    def rebinding_getaddrinfo(host, port, *args, **kwargs):
        if host == "rebind.example.com":
            dns_calls["count"] += 1
            if dns_calls["count"] == 1:
                return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0))]
            # Simulated attacker DNS rebinding to loopback on any subsequent lookup!
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 0))]
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0))]

    monkeypatch.setattr(socket, "getaddrinfo", rebinding_getaddrinfo)

    def fake_create_connection(address, *args, **kwargs):
        target_host = address[0]
        if target_host == "rebind.example.com":
            # Simulate standard socket.create_connection calling getaddrinfo again -> rebinds to 127.0.0.1
            resolved_ip = rebinding_getaddrinfo(target_host, address[1])[0][4][0]
            connected_targets.append(resolved_ip)
        else:
            connected_targets.append(target_host)
        raise OSError("Simulated network stop after recording target IP")

    monkeypatch.setattr(socket, "create_connection", fake_create_connection)

    with pytest.raises(ExtractionError):
        extract_from_url("http://rebind.example.com/article")

    # Must resolve only once during validation and connect directly to the validated IP (never 127.0.0.1)
    assert connected_targets == ["93.184.216.34"]
    assert "127.0.0.1" not in connected_targets
