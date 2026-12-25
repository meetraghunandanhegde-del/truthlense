# TruthLens REST API Reference

Base URL (local development): `http://127.0.0.1:8000/api` (also proxied at `/api` from Vite on port `5173`).

Interactive Swagger documentation is available at `http://localhost:8000/docs`.

---

## System & Health

### `GET /api/health`
Returns basic API readiness and Demo Mode status.
```json
{
  "status": "healthy",
  "app": "TruthLens API",
  "version": "1.0.0",
  "demo_mode": true
}
```

### `GET /api/health/services`
Pings database configuration, NewsAPI configuration state, and local Ollama (`/api/tags` with a 2s timeout).

### `GET /api/settings/status`
Returns safe non-secret configuration metadata (`demo_mode`, `ollama_base_url`, `ollama_model`, `news_api_configured`, `tavily_configured`, `enable_tavily`, `enable_fact_check_api`, `max_article_characters`, `max_claims_per_article`).

---

## News Discovery

### `GET /api/news/search`
Query parameters:
- `q` (string, default `technology`)
- `page` (int >= 1, default `1`)
- `page_size` (int <= 20, default `10`)
- `sort_by` (`publishedAt` | `relevancy` | `popularity`)
- `language` (`en` | `es` | `fr` | `de`, default `en`)
- `from_date` (optional `YYYY-MM-DD`)

Falls back to curated `[DEMO]` articles whenever `NEWS_API_KEY` is unconfigured or a NewsAPI request fails.

---

## Article Submission & Pipeline Initiation

All submission endpoints persist or reuse deduplicated articles (`content_hash` SHA-256), create an `Analysis` job, enqueue `run_analysis_pipeline(analysis.id)` in FastAPI `BackgroundTasks`, and immediately return:
```json
{
  "article_id": 4,
  "analysis_id": 4,
  "status": "pending",
  "message": "Article text accepted. Verification pipeline initiated."
}
```

- `POST /api/articles/from-url` (alias `/api/articles/url`, `/api/analyses/url`): Body `{"url": "https://..."}` — extracts article with Trafilatura; returns `422` with manual-paste fallback guidance if blocked or unreadable.
- `POST /api/articles/from-text` (alias `/api/articles/text`, `/api/analyses/text`): Body `{"content": "...", "title": "...", "source_name": "..."}` — validates 100–50,000 characters.
- `POST /api/articles/from-sample` (alias `/api/articles/sample`, `/api/analyses/sample`): Body `{"sample_id": "tech" | "ev" | "climate"}` — loads seeded sample report.
- `POST /api/articles/from-search` (alias `/api/articles/search-article`, `/api/analyses/search-article`): Imports a selected news search item.

---

## Analyses, Polling & Export

- `GET /api/analyses/{analysis_id}/status` — Polling endpoint returning `status`, `progress_step`, `current_step`, `total_steps`, `progress_percent`, `progress_message`, `current_step_name`, and `error_message`.
- `GET /api/analyses/{analysis_id}` — Full report including `article`, `claims` (with nested `evidence_items`), `sources`, and `language_signals`.
- `GET /api/analyses/{analysis_id}/claims` — Claims list for the analysis.
- `GET /api/analyses/{analysis_id}/sources` — Sources list with `credibility_score`, `credibility_label`, and `source_type`.
- `GET /api/analyses/{analysis_id}/evidence` — Evidence snippets linked to claims.
- `GET /api/analyses/{analysis_id}/report` — Structured JSON report bundle.
- `GET /api/analyses/{analysis_id}/report/markdown` — Downloadable `text/markdown` verification report.
- `DELETE /api/analyses/{analysis_id}` — Deletes an analysis and cascades to claims/sources/evidence.

---

## History

- `GET /api/history` — Returns up to 50 most recent analyses with article summaries.
- `DELETE /api/history` — Clears all local analysis and article records.
