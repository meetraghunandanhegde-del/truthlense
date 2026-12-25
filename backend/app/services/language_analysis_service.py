"""
language_analysis_service.py — Analyzes presentation style and emotional framing
separately from factual truth assessment.

Detects the 12 writing-style signals specified in Section 4.10:
- Sensational headline
- Excessive capitalization
- Fear-based wording
- Anger-based wording
- False urgency
- Absolutist language
- Personal attacks
- Unsupported appeal to authority
- One-sided framing
- Opinion presented as fact
- Excessive certainty
- Missing citations for major numerical claims

Uses Ollama (prompts/language_analysis.txt) when available with a JSON repair retry,
verifies that returned example phrases actually appear in the article, and falls
back cleanly to deterministic heuristic detection when Ollama is offline.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Optional

import httpx

from app.config import settings
from app.services.ollama_client import _load_prompt, _post_ollama_generate

logger = logging.getLogger(__name__)

LANGUAGE_DISCLAIMER = (
    "Language signals describe presentation style. "
    "Emotional language does not prove that an article is false."
)

_COMMON_ACRONYMS = {
    "AI", "EV", "US", "USA", "UK", "EU", "UN", "GDP", "CEO", "CFO", "CTO",
    "API", "LLM", "LED", "PV", "MIT", "IEEE", "NASA", "NOAA", "IRENA", "IEA",
    "WHO", "CDC", "NIH", "FDA", "IMF", "BMS", "FOB", "REM", "WH", "KWH", "GW",
    "MW", "CO2", "HTTP", "HTTPS", "URL", "SQL", "JSON", "PDF", "HTML", "TOPCON",
}

_SIGNAL_PATTERNS: list[tuple[str, str, list[str], str]] = [
    (
        "Fear-based wording",
        "medium",
        [
            r"\b(terrifying|catastrophic|devastating|horrifying|alarming|apocalyptic|fatal|panic|collapse|threaten(?:s|ing)?)\b",
        ],
        "Uses alarming or threat-focused vocabulary that can heighten reader anxiety.",
    ),
    (
        "Anger-based wording",
        "medium",
        [
            r"\b(outrageous|disgraceful|betrayal|corrupt(?:ion)?|scandal(?:ous)?|furious|infuriating|shameful|traitor)\b",
        ],
        "Uses emotionally charged wording associated with outrage or moral condemnation.",
    ),
    (
        "False urgency",
        "medium",
        [
            r"\b(act now|before it'?s too late|running out of time|wake up|must act immediately|urgent warning)\b",
        ],
        "Creates time pressure urging immediate belief or action without measured context.",
    ),
    (
        "Absolutist language",
        "medium",
        [
            r"\b(100%|zero[- ]error|always|never|completely obsolete|totally|guaranteed|impossible|everyone knows|undeniably)\b",
        ],
        "Applies sweeping, all-or-nothing terms where real-world evidence often involves nuance or exceptions.",
    ),
    (
        "Personal attacks",
        "high",
        [
            r"\b(incompetent|liar|fraudster|clown|idiot|stupid|corrupt hacks?|brainwashed)\b",
        ],
        "Targets individuals or groups with derogatory labels instead of addressing verifiable evidence.",
    ),
    (
        "Unsupported appeal to authority",
        "low",
        [
            r"\b(experts say|scientists agree|insiders reveal|sources close to|many people say|studies prove)\b",
        ],
        "Appeals to unnamed authorities or unspecified studies instead of citing named researchers or publications.",
    ),
    (
        "Opinion presented as fact",
        "low",
        [
            r"\b(obviously|clearly|without a doubt|the truth is|it is undeniable that|plainly)\b",
        ],
        "Frames evaluative or interpretive judgments as settled, self-evident facts.",
    ),
    (
        "Excessive certainty",
        "medium",
        [
            r"\b(will definitely|certainly will|bound to|virtually impossible|unquestionably|proven beyond doubt)\b",
        ],
        "States projections or contested assertions with high certainty not supported by caveats.",
    ),
]


def _extract_json_object(raw: str) -> str:
    cleaned = re.sub(r"```(?:json)?", "", raw).strip()
    start = cleaned.find("{")
    if start == -1:
        return "{}"
    depth = 0
    for idx, ch in enumerate(cleaned[start:], start=start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return cleaned[start : idx + 1]
    return "{}"


def _find_sentence_with_match(text: str, start_pos: int, end_pos: int) -> str:
    """Return a clean verbatim snippet around a regex match inside text."""
    left = max(text.rfind(".", 0, start_pos), text.rfind("\n", 0, start_pos))
    right_candidates = [pos for pos in (text.find(".", end_pos), text.find("!", end_pos), text.find("?", end_pos), text.find("\n", end_pos)) if pos != -1]
    right = min(right_candidates) + 1 if right_candidates else len(text)
    snippet = text[left + 1 : right].strip()
    if len(snippet) > 220:
        snippet = text[max(0, start_pos - 40) : min(len(text), end_pos + 80)].strip()
    return snippet


def detect_language_signals_heuristic(title: str, content: str) -> dict[str, Any]:
    """
    Deterministically detect writing-style signals and compute emotional tone metrics.
    Every returned example_phrase is strictly verbatim from title or content.
    """
    title_str = (title or "").strip()
    body_str = (content or "").strip()
    combined = f"{title_str}\n{body_str}".strip()

    signals: list[dict[str, Optional[str]]] = []
    seen_names: set[str] = set()

    # 1. Sensational headline
    headline_rx = re.compile(
        r"\b(shocking|stunned|astounding|bombshell|plummet|skyrocket|miracle|unbelievable|explosive|zero[- ]error|breakthrough|unprecedented)\b|[!]{1,}",
        re.IGNORECASE,
    )
    hm = headline_rx.search(title_str)
    if hm:
        seen_names.add("Sensational headline")
        signals.append({
            "signal_name": "Sensational headline",
            "severity": "medium",
            "explanation": "Headline uses dramatic or attention-maximizing phrasing rather than neutral descriptive language.",
            "example_phrase": title_str[:220],
        })

    # 2. Excessive capitalization
    caps_matches = [
        m for m in re.finditer(r"\b([A-Z]{4,})\b", combined)
        if m.group(1) not in _COMMON_ACRONYMS
    ]
    if len(caps_matches) >= 2:
        first_cap = caps_matches[0]
        seen_names.add("Excessive capitalization")
        signals.append({
            "signal_name": "Excessive capitalization",
            "severity": "low",
            "explanation": "Repeated all-caps words emphasize emotional tone visually rather than analytically.",
            "example_phrase": _find_sentence_with_match(combined, first_cap.start(), first_cap.end()),
        })

    # 3–10. Pattern-based signals
    for signal_name, default_sev, patterns, explanation in _SIGNAL_PATTERNS:
        if signal_name in seen_names:
            continue
        for pat in patterns:
            m = re.search(pat, combined, re.IGNORECASE)
            if m:
                seen_names.add(signal_name)
                signals.append({
                    "signal_name": signal_name,
                    "severity": default_sev,
                    "explanation": explanation,
                    "example_phrase": _find_sentence_with_match(combined, m.start(), m.end()),
                })
                break

    # 11. One-sided framing (strong claims without hedging/counterpoint markers)
    counterpoint_rx = re.compile(
        r"\b(however|although|critics|caution|nevertheless|on the other hand|conversely|despite|limitations?|dispute)\b",
        re.IGNORECASE,
    )
    if len(body_str) >= 250 and not counterpoint_rx.search(body_str) and len(signals) >= 1:
        seen_names.add("One-sided framing")
        first_sent = body_str.split(".")[0].strip()
        signals.append({
            "signal_name": "One-sided framing",
            "severity": "low",
            "explanation": "Article presents assertions without acknowledging counterarguments, caveats, or alternative viewpoints.",
            "example_phrase": first_sent[:220] if first_sent else None,
        })

    # 12. Missing citations for major numerical claims
    attribution_rx = re.compile(
        r"\b(according to|report|study|published|data|survey|figures?|agency|university|journal|institute|lab|ministry|department|irena|iea|nature|fda|who)\b",
        re.IGNORECASE,
    )
    for sent in re.split(r"(?<=[.!?])\s+", body_str):
        if re.search(r"\b\d+(?:\.\d+)?%|\$\d+|\b\d+\s*(?:million|billion|trillion)\b", sent, re.IGNORECASE):
            if not attribution_rx.search(sent):
                seen_names.add("Missing citations for major numerical claims")
                signals.append({
                    "signal_name": "Missing citations for major numerical claims",
                    "severity": "medium",
                    "explanation": "A prominent quantitative or financial figure appears in this sentence without naming a source or study.",
                    "example_phrase": sent.strip()[:220],
                })
                break

    # Compute emotional score (0.0 .. 1.0)
    severity_weights = {"low": 0.10, "medium": 0.18, "high": 0.28}
    raw_score = sum(severity_weights.get(s["severity"] or "low", 0.10) for s in signals)
    score = round(min(1.0, raw_score), 2)

    if score >= 0.55:
        label = "High emotional / sensationalist framing"
    elif score >= 0.28:
        label = "Moderate emotional framing"
    elif score >= 0.10:
        label = "Mild stylistic signals"
    else:
        label = "Objective and measured tone"

    return {
        "emotional_score": score,
        "emotional_label": label,
        "signals": signals,
    }


def _sanitise_llm_language_output(
    raw_json_str: str,
    title: str,
    content: str,
) -> Optional[dict[str, Any]]:
    """Parse and ground-check Ollama language analysis JSON output."""
    try:
        data = json.loads(_extract_json_object(raw_json_str))
    except json.JSONDecodeError:
        return None

    if not isinstance(data, dict) or "signals" not in data:
        return None

    combined_lower = f"{title}\n{content}".lower()
    raw_signals = data.get("signals")
    if not isinstance(raw_signals, list):
        return None

    cleaned_signals: list[dict[str, Optional[str]]] = []
    for item in raw_signals[:12]:
        if not isinstance(item, dict):
            continue
        name = str(item.get("signal_name", "")).strip()
        explanation = str(item.get("explanation", "")).strip()
        if not name or not explanation:
            continue
        severity = str(item.get("severity", "low")).lower().strip()
        if severity not in {"low", "medium", "high"}:
            severity = "low"

        ex_phrase = item.get("example_phrase")
        if ex_phrase is not None:
            ex_str = str(ex_phrase).strip()
            # Guard against hallucinated quotes: keep example_phrase only if present in article
            if not ex_str or ex_str.lower() not in combined_lower:
                ex_phrase = None
            else:
                ex_phrase = ex_str[:240]

        cleaned_signals.append({
            "signal_name": name[:120],
            "severity": severity,
            "explanation": explanation[:400],
            "example_phrase": ex_phrase,
        })

    try:
        score = float(data.get("emotional_score", 0.0))
        score = round(max(0.0, min(1.0, score)), 2)
    except (TypeError, ValueError):
        score = round(min(1.0, len(cleaned_signals) * 0.15), 2)

    label = str(data.get("emotional_label", "")).strip() or (
        "High emotional / sensationalist framing"
        if score >= 0.55
        else "Moderate emotional framing"
        if score >= 0.28
        else "Mild stylistic signals"
        if score >= 0.10
        else "Objective and measured tone"
    )

    return {
        "emotional_score": score,
        "emotional_label": label[:80],
        "signals": cleaned_signals,
    }


async def analyze_language_signals(
    title: str,
    content: str,
    use_ollama: bool = True,
) -> dict[str, Any]:
    """
    Analyze article presentation style using Ollama when reachable, falling back
    to deterministic heuristic signal detection when offline or invalid JSON.
    """
    heuristic = detect_language_signals_heuristic(title, content)
    if not use_ollama:
        return heuristic

    template = _load_prompt(
        "language_analysis.txt",
        "Analyze writing style signals for:\nTitle: {title}\nText:\n{article_text}",
    )
    prompt = (
        template.replace("{title}", title or "Untitled")
        .replace("{article_text}", (content or "")[:6000])
    )
    timeout = httpx.Timeout(connect=1.5, read=30.0, write=5.0, pool=3.0)

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            raw = await _post_ollama_generate(
                client,
                prompt,
                system="You analyze writing-style signals neutrally. Return ONLY valid JSON.",
            )
            parsed = _sanitise_llm_language_output(raw, title, content)
            if parsed is None and raw.strip():
                repair_prompt = (
                    "Convert this into ONLY a valid JSON object with keys emotional_score, "
                    "emotional_label, and signals (list of signal_name, severity, explanation, example_phrase):\n\n"
                    f"{raw[:3000]}"
                )
                repaired = await _post_ollama_generate(
                    client,
                    repair_prompt,
                    system="Return ONLY valid JSON.",
                )
                parsed = _sanitise_llm_language_output(repaired, title, content)

            if parsed is not None:
                # Merge any deterministic signals missed by LLM so major numeric/headline cues stay visible
                existing_names = {s["signal_name"].lower() for s in parsed["signals"]}
                for hs in heuristic["signals"]:
                    if hs["signal_name"].lower() not in existing_names and len(parsed["signals"]) < 12:
                        parsed["signals"].append(hs)
                return parsed
    except Exception as exc:
        logger.debug("Ollama language analysis unavailable (using heuristic fallback): %s", exc)

    return heuristic
