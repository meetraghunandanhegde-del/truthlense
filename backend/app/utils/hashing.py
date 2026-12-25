from __future__ import annotations

import hashlib
import re


def compute_content_hash(text: str) -> str:
    """Compute a deterministic SHA-256 hash of normalized article content."""
    # Normalize whitespace and lowercasing to handle minor variations
    normalized = re.sub(r"\s+", " ", text.strip().lower())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()
