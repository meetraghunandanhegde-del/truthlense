# TruthLens Evaluation Framework

Because TruthLens is an assistive verification pipeline rather than a binary classifier, evaluating quality requires measuring **claim extraction**, **citation faithfulness**, **verdict calibration**, and **system reliability** across a controlled benchmark set.

---

## Benchmark Dataset Design (30–50 Claims)

Construct a manual evaluation set of **10–12 short articles (30–50 total annotated claims)** spanning:
1. **Supported factual reporting** (e.g., published energy statistics, confirmed scientific studies)
2. **Mixed / nuanced claims** (accurate data paired with an exaggerated headline or partial context)
3. **Disputed claims** (assertions contradicted by peer-reviewed literature or multiple newsrooms)
4. **Unverified / novel claims** (no independent coverage available yet)
5. **Opinions & predictions** (value judgments and forward-looking market/policy projections)
6. **Emotionally framed but factually mixed articles** (to verify emotional language does not auto-flip verdicts to `disputed`)

For each article, human annotators label:
- Gold checkable claims (`text`, `claim_type`, `importance`)
- Gold claim verdicts (`supported`, `mostly_supported`, `partially_supported`, `disputed`, `unverified` / `insufficient_evidence`, `opinion`, `prediction`)
- Whether retrieved evidence snippets actually support/contradict the cited claim

---

## Core Evaluation Metrics

| Metric | Definition | Target / Goal |
|--------|------------|---------------|
| **Claim Extraction Precision** | $\frac{\text{Extracted claims matching a gold checkable claim}}{\text{Total extracted claims}}$ | $\ge 0.80$ |
| **Claim Extraction Recall** | $\frac{\text{Gold checkable claims found by TruthLens}}{\text{Total gold checkable claims}}$ | $\ge 0.75$ |
| **Claim Extraction F1** | Harmonic mean of extraction precision & recall | $\ge 0.77$ |
| **Evidence Relevance** | Share of retrieved evidence snippets judged topically relevant to their target claim | $\ge 0.80$ |
| **Citation Correctness** *(Critical)* | Does the cited source URL/snippet actually support or contradict the exact sentence that cites it without fabrication? | **$1.00$ (100% grounded)** |
| **Verdict Accuracy** | Share of claims whose predicted verdict matches the annotated gold verdict | $\ge 0.75$ |
| **Macro F1 (Verdict Classes)** | Unweighted average F1 across verdict categories (prevents majority-class bias) | $\ge 0.70$ |
| **High-Confidence Error Rate** | Share of claims with `confidence >= 0.80` whose verdict is wrong (especially false `supported` on disputed claims) | $< 0.05$ |
| **Average Analysis Time** | End-to-end wall-clock time from submission to `status = completed` (with local Ollama vs fallback) | $< 25\text{s}$ (local LLM) / $< 6\text{s}$ (fallback) |
| **External API Calls / Article** | Number of NewsAPI queries executed per article (capped at 3 per pipeline run) | $\le 3$ |
| **Estimated Cost (External Providers)** | `$0.00` in default Ollama + Demo Mode; tracks token/API usage if Gemini/OpenAI or paid NewsAPI tiers are enabled later | `$0.00` MVP default |
| **Pipeline Failure Rate** | Percentage of valid submissions ending in `status = failed` | $< 0.02$ |

---

## Regression Verification Workflow

1. **Automated Unit & Integration Suite** (`backend/tests/`):
   - Verifies deterministic verdict rules (`test_verdict_service.py`), 12-signal language analysis & quote grounding (`test_language_analysis.py`), Ollama JSON parsing & repair prompts (`test_ollama_client.py`), ingestion validators & polling (`test_article_input.py`), demo reports (`test_demo_analysis.py`), and health/settings (`test_health.py`).
2. **Manual Citation Audit**:
   - After changing prompts (`backend/app/prompts/`) or matching thresholds (`evidence_service.py`), re-run 5 sample articles, export Markdown reports via `/api/analyses/{id}/report/markdown`, and verify every `[C#-E#]` citation verbatim against its source URL.
