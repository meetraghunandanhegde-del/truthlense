from __future__ import annotations

from datetime import datetime
from typing import Optional, Dict, Any
from urllib.parse import urlparse
import trafilatura

from app.utils.validators import is_valid_url, validate_article_text


class ExtractionError(Exception):
    """Raised when an article cannot be extracted from a URL."""
    pass


def extract_from_url(url: str, max_chars: int = 50_000) -> Dict[str, Any]:
    """
    Extract article content and metadata from a URL using Trafilatura.
    Never bypasses logins, paywalls, or bot gates.
    Returns clean dictionary of article properties or raises ExtractionError.
    """
    if not is_valid_url(url):
        raise ExtractionError("Invalid web address. Please provide a full URL starting with http:// or https://")

    try:
        domain = urlparse(url).netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]

        # Fetch URL content
        downloaded = trafilatura.fetch_url(url)
        if not downloaded:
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
            # Fallback title from domain or first line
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
            "url": url,
            "input_method": "url",
        }

    except ExtractionError:
        raise
    except Exception as exc:
        raise ExtractionError(
            f"An unexpected error occurred while extracting the article: {str(exc)}. "
            "Please try pasting the article text directly."
        )
