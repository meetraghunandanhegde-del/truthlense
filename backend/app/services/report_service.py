"""
report_service.py — Structured JSON and Markdown report generation.

Follows Spec 4.13: Reports include article info, overall assessment, summary
metrics, claims, verdicts, confidence, explanations, evidence snippets, source
URLs, language analysis, limitations, and analysis timestamp.
"""
from __future__ import annotations

from typing import Any


def build_markdown_report(
    analysis: Any,
    claims: list[Any],
    sources: list[Any],
    evidence: list[Any],
) -> str:
    """Render a complete, portable Markdown verification report."""
    article = getattr(analysis, "article", None)
    title = getattr(article, "title", None) or "Untitled Article"
    source_name = getattr(article, "source_name", None) or "Unknown Source"
    source_domain = getattr(article, "source_domain", None) or ""
    url = getattr(article, "url", None) or "N/A"
    published_at = getattr(article, "published_at", None) or "Unknown"
    completed_at = getattr(analysis, "completed_at", None) or getattr(analysis, "created_at", None)

    assessment = getattr(analysis, "overall_assessment", None) or "Pending"
    overall_conf = getattr(analysis, "overall_confidence", None)
    conf_str = f"{round(overall_conf * 100)}%" if overall_conf is not None else "N/A"
    emo_score = getattr(analysis, "emotional_language_score", None)
    emo_label = getattr(analysis, "emotional_language_label", None) or "Objective and measured tone"

    ev_by_claim: dict[int, list[Any]] = {}
    for ev in evidence:
        ev_by_claim.setdefault(ev.claim_id, []).append(ev)

    lines: list[str] = [
        f"# TruthLens Verification Report",
        "",
        f"**Article:** {title}",
        f"**Publisher / Source:** {source_name}" + (f" (`{source_domain}`)" if source_domain else ""),
        f"**Source URL:** {url}",
        f"**Published At:** {published_at}",
        f"**Analyzed At:** {completed_at}",
        "",
        "---",
        "",
        "## Overall Assessment",
        "",
        f"- **Assessment:** {assessment}",
        f"- **Estimated Confidence:** {conf_str}",
        f"- **Total Claims Reviewed:** {getattr(analysis, 'total_claims', len(claims))}",
        f"  - Supported: {getattr(analysis, 'supported_count', 0)}",
        f"  - Mostly Supported: {getattr(analysis, 'mostly_supported_count', 0)}",
        f"  - Partially Supported: {getattr(analysis, 'partially_supported_count', 0)}",
        f"  - Disputed: {getattr(analysis, 'disputed_count', 0)}",
        f"  - Unverified / Insufficient Evidence: {getattr(analysis, 'unverified_count', 0)}",
        f"  - Opinion: {getattr(analysis, 'opinion_count', 0)}",
        f"  - Prediction: {getattr(analysis, 'prediction_count', 0)}",
        "",
        "## Language & Framing Analysis",
        "",
        f"- **Detected Tone:** {emo_label}",
        f"- **Emotional Language Density:** {round(emo_score * 100) if emo_score is not None else 0}%",
        "",
        "> *Language signals describe presentation style. Emotional language does not prove that an article is false.*",
        "",
    ]

    lang_signals = getattr(analysis, "language_signals", None) or []
    if lang_signals:
        lines.append("**Detected Presentation Signals:**")
        for sig in lang_signals:
            s_name = sig.get("signal_name", "Signal") if isinstance(sig, dict) else getattr(sig, "signal_name", "Signal")
            s_sev = sig.get("severity", "low") if isinstance(sig, dict) else getattr(sig, "severity", "low")
            s_exp = sig.get("explanation", "") if isinstance(sig, dict) else getattr(sig, "explanation", "")
            s_ex = sig.get("example_phrase") if isinstance(sig, dict) else getattr(sig, "example_phrase", None)
            line = f"- **{s_name}** (`{s_sev}`): {s_exp}"
            if s_ex:
                line += f' — *Example: "{s_ex}"*'
            lines.append(line)
        lines.append("")

    lines.extend([
        "---",
        "",
        "## Claim-by-Claim Breakdown",
        "",
    ])

    for claim in claims:
        c_conf = f"{round(claim.confidence * 100)}%" if claim.confidence is not None else "N/A"
        lines.extend([
            f"### Claim #{claim.claim_number}: {claim.text}",
            "",
            f"- **Type:** `{claim.claim_type}` | **Importance:** `{claim.importance}`",
            f"- **Verdict:** `{claim.verdict}` | **Estimated Confidence:** {c_conf}",
            f"- **Explanation:** {claim.explanation or 'No explanation provided.'}",
            "",
        ])

        claim_ev = ev_by_claim.get(claim.id, [])
        if claim_ev:
            lines.append("**Evidence Snippets:**")
            for idx, ev in enumerate(claim_ev, start=1):
                rel = ev.relationship_type
                rel_score = f"{round(ev.relevance_score * 100)}%" if ev.relevance_score is not None else "N/A"
                lines.append(
                    f"{idx}. **[{rel}]** *\"{ev.snippet}\"* — {ev.source_name} ({ev.source_url or ev.source_domain}) · Relevance: {rel_score}"
                )
            lines.append("")
        else:
            lines.append("*No corroborating or contradicting evidence snippets recorded.*\n")

    lines.extend([
        "---",
        "",
        "## Consulted Sources",
        "",
    ])

    if sources:
        for s in sources:
            q_score = f"{round(s.credibility_score * 100)}%" if s.credibility_score is not None else "N/A"
            lines.append(
                f"- **{s.name}** (`{s.domain}`) — Category: `{s.source_type}` · Assistive Score: {q_score} ({s.credibility_label or 'Estimated'}) · {s.url}"
            )
    else:
        lines.append("- No external sources retrieved during this run.")

    lines.extend([
        "",
        "---",
        "",
        "## Limitations & Disclaimer",
        "",
        "- TruthLens is an AI-assisted research tool. It does not guarantee truth and must not replace human judgment or professional fact-checking.",
        "- Source quality scores are assistive estimates based on publisher type, transparency, and recency — not absolute rankings of truth.",
        "- NewsAPI coverage alone does not constitute definitive proof.",
    ])

    return "\n".join(lines)
