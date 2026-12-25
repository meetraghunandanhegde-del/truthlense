"""
source_quality_service.py — Transparent heuristic source-quality estimation.

Follows TruthLens Product Rules & Section 13:
- Categorizes publishers into standard categories (Government, University/research,
  News organization, Fact-checking organization, Industry report, Blog/opinion, Unknown).
- Computes an assistive score from publisher baseline, author presence, publication
  date availability, and recency.
- Never labels any source as universally "unreliable"; uses transparent explanatory wording.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse

SOURCE_QUALITY_DISCLAIMER = (
    "Source quality is an assistive estimate based on publisher type, transparency, "
    "recency, and available evidence. It is not an absolute ranking of truth."
)

# Domain lookup tables -> (category_key, category_display, baseline_score)
_GOVERNMENT_DOMAINS = {
    "who.int", "cdc.gov", "nih.gov", "nasa.gov", "noaa.gov", "epa.gov",
    "bls.gov", "census.gov", "energy.gov", "irena.org", "iea.org",
    "un.org", "worldbank.org", "imf.org", "europa.eu", "gov.uk",
}

_ACADEMIC_DOMAINS = {
    "nature.com", "science.org", "thelancet.com", "nejm.org", "bmj.com",
    "jamanetwork.com", "ieee.org", "spectrum.ieee.org", "arxiv.org",
    "pubmed.ncbi.nlm.nih.gov", "pnas.org", "cell.com", "springer.com",
    "sciencedirect.com", "mit.edu", "stanford.edu", "harvard.edu", "ox.ac.uk",
}

_FACT_CHECKING_DOMAINS = {
    "snopes.com", "politifact.com", "factcheck.org", "fullfact.org",
    "afp.com", "reuters.com/fact-check", "apnews.com/hub/ap-fact-check",
}

_NEWS_ORGANIZATION_DOMAINS = {
    "apnews.com", "reuters.com", "bbc.com", "bbc.co.uk", "nytimes.com",
    "washingtonpost.com", "theguardian.com", "economist.com", "ft.com",
    "wsj.com", "npr.org", "pbs.org", "bloomberg.com", "cnbc.com",
    "techcrunch.com", "arstechnica.com", "wired.com", "technologyreview.com",
    "theatlantic.com", "axios.com", "politico.com", "thehindu.com",
    "indianexpress.com", "healthline.com",
}

_INDUSTRY_REPORT_DOMAINS = {
    "about.bnef.com", "bnef.com", "mckinsey.com", "gartner.com",
    "deloitte.com", "pwc.com", "lazard.com", "weforum.org", "pewresearch.org",
}

_BLOG_OPINION_DOMAINS = {
    "medium.com", "substack.com", "wordpress.com", "blogspot.com",
    "tumblr.com", "reddit.com", "x.com", "twitter.com", "facebook.com",
}


def extract_domain(url: str) -> str:
    """Extract normalized lowercase root domain without www. prefix."""
    if not url:
        return ""
    try:
        netloc = urlparse(url.strip()).netloc.lower()
        if netloc.startswith("www."):
            netloc = netloc[4:]
        return netloc.split(":")[0]
    except Exception:
        return ""


def classify_source_category(domain: str, url: str = "") -> tuple[str, str, float]:
    """
    Return (source_type_code, category_label, baseline_score) for a domain/URL.
    """
    d = domain.lower().strip()
    u = url.lower().strip()

    if any(fc in u or d == fc or d.endswith("." + fc) for fc in _FACT_CHECKING_DOMAINS):
        return "fact_checking", "Fact-checking organization", 0.90

    if d in _GOVERNMENT_DOMAINS or d.endswith(".gov") or d.endswith(".gov.uk") or d.endswith(".int"):
        return "government", "Government", 0.90

    if d in _ACADEMIC_DOMAINS or d.endswith(".edu") or d.endswith(".ac.uk"):
        return "university_research", "University/research", 0.90

    if d in _INDUSTRY_REPORT_DOMAINS:
        return "industry_report", "Industry report", 0.78

    if d in _NEWS_ORGANIZATION_DOMAINS:
        return "news_organization", "News organization", 0.84

    if d in _BLOG_OPINION_DOMAINS:
        return "blog_opinion", "Blog/opinion", 0.48

    if d and d != "example.com":
        return "unknown", "Unknown", 0.55

    return "unknown", "Unknown", 0.45


def evaluate_source_quality(
    url: str = "",
    domain: Optional[str] = None,
    author: Optional[str] = None,
    published_at: Optional[datetime | str] = None,
    is_demo: bool = False,
) -> dict:
    """
    Compute transparent assistive source-quality score, label, and explanation.

    Returns dict with keys:
    - source_type (str)
    - category_label (str)
    - quality_score (float in 0.0..1.0)
    - quality_label (str)
    - explanation (str)
    """
    norm_domain = (domain or extract_domain(url)).lower().strip()
    source_type, category_label, score = classify_source_category(norm_domain, url)

    reasons: list[str] = [f"Category: {category_label} (baseline {int(score * 100)}%)"]

    # Transparency adjustments
    if author and str(author).strip():
        score += 0.04
        reasons.append("named author present (+4%)")

    parsed_date: Optional[datetime] = None
    if isinstance(published_at, datetime):
        parsed_date = published_at
    elif isinstance(published_at, str) and published_at.strip():
        try:
            parsed_date = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
        except Exception:
            parsed_date = None

    if parsed_date is not None:
        score += 0.04
        reasons.append("publication date available (+4%)")
        try:
            now = datetime.now(timezone.utc)
            dt_aware = parsed_date if parsed_date.tzinfo else parsed_date.replace(tzinfo=timezone.utc)
            age_days = (now - dt_aware).days
            if 0 <= age_days <= 180:
                score += 0.03
                reasons.append("recent publication within 180 days (+3%)")
        except Exception:
            pass

    if is_demo:
        # Keep demo articles clearly bounded so they don't appear artificially authoritative
        score = min(score, 0.85)

    score = round(max(0.10, min(0.98, score)), 2)

    if score >= 0.85:
        quality_label = "High Assistive Score"
    elif score >= 0.68:
        quality_label = "Moderate-High Assistive Score"
    elif score >= 0.52:
        quality_label = "Moderate Assistive Score"
    else:
        quality_label = "Lower Assistive Score"

    if score < 0.60:
        explanation = (
            "This source received a lower assistive quality score because its publisher, "
            "methodology, or supporting references could not be independently verified. "
            f"({'; '.join(reasons)})"
        )
    else:
        explanation = f"Assistive quality estimate ({quality_label}): {'; '.join(reasons)}."

    return {
        "source_type": source_type,
        "category_label": category_label,
        "quality_score": score,
        "quality_label": quality_label,
        "explanation": explanation,
    }
