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
