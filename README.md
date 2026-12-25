# TruthLens

> **Understand the evidence behind the headline.**

TruthLens is an AI-assisted news claim verification and source credibility platform. Instead of labeling an entire article as "fake" or "real," it breaks articles into individual factual claims, statistics, predictions, and opinions, retrieves related coverage, evaluates source-quality transparency, detects writing-style framing signals, and generates a citation-backed report with explicit confidence estimates and uncertainty communication.

---

## Problem Statement

Modern readers encounter dense headlines combining verified statistics, forward-looking predictions, attributed opinions, and emotionally charged framing in the same article. Binary "true/false" labels oversimplify nuanced reporting and hide why a claim is supported, mixed, disputed, or unverified. TruthLens acts as an **assistive research tool** that exposes claim-level evidence and citations so readers can inspect primary sources directly.

---

## Key Features

- **4 Article Input Modes**: News discovery search (NewsAPI + Demo fallback), URL extraction (`Trafilatura`), raw text paste with validation, and 3 curated sample articles.
- **WhatsApp Forward Checker**: Extracts up to 3 checkable claims from pasted forwards and checks Google Fact Check Tools API (`claims:search`) with match alignment checks.
- **7-Step Asynchronous Pipeline**: Non-blocking background workflow with frontend status polling (`Reading article` → `Extracting claims` → `Finding related coverage` → `Comparing evidence` → `Evaluating source quality` → `Analyzing language signals` → `Preparing report`).
- **Hybrid AI + Deterministic Architecture**: Local LLM (`Ollama` / `llama3.2:3b`) extracts structured claims, repairs malformed JSON on retry, and drafts evidence-grounded explanations; deterministic Python logic calculates evidence matching, assistive source quality scores, verdicts, and confidence estimates.
- **12-Signal Language & Framing Analysis**: Flags sensational headlines, excessive capitalization, fear/anger wording, false urgency, absolutist terms, unsupported authority appeals, and uncited numerical claims — paired with the explicit reminder that *emotional language does not prove falsehood*.
- **Interactive Results & Sources Explorer**: Expandable claim cards, slide-over Evidence Drawer with citation IDs, searchable/filterable Sources Explorer, and verdict distribution charts.
- **Persistent History & Exports**: SQLite storage with history search, delete, clear-history, **Markdown (`.md`)**, **JSON**, and **Print/PDF** report exports.
- **Zero-Config Demo Mode**: Works offline without external API keys for demonstrations and interviews.

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, React Router v6, TanStack Query, Recharts, Lucide React |
| **Backend** | Python 3.11+, FastAPI, Uvicorn (dual-stack IPv4/IPv6 launcher), Pydantic v2, SQLAlchemy 2, httpx |
| **Local LLM** | Ollama (`llama3.2:3b`, configurable via `OLLAMA_MODEL`) |
| **News Discovery** | NewsAPI `/v2/everything` (with Demo Mode fallback) |
| **Article Extraction** | Trafilatura |
| **Database** | SQLite (`backend/data/truthlens.db`) |

---

## Architecture

```mermaid
flowchart TD
    A[User] --> B[React Frontend]
    B --> C[FastAPI Backend]
    C --> D[Article Extractor]
    C --> E[NewsAPI]
    C --> F[Ollama]
    F --> G[Claim Extraction]
    E --> H[Related Sources]
    G --> I[Evidence Comparison]
    H --> I
    I --> J[Verdict Aggregation]
    J --> K[SQLite Database]
    K --> B
```

Detailed guides live in [docs/architecture.md](docs/architecture.md), [docs/api.md](docs/api.md), [docs/evaluation.md](docs/evaluation.md), and [docs/ui-system.md](docs/ui-system.md).

---

## Beginner Installation & Setup (Windows PowerShell)

### Prerequisites
Install these tools first:
1. **Node.js 20 LTS** (or newer LTS): `https://nodejs.org/`
2. **Python 3.11+**: `https://www.python.org/downloads/` (check *"Add Python to PATH"*)
3. **Git**: `https://git-scm.com/`
4. **Ollama** *(optional for live local LLM; Demo fallback works without it)*: `https://ollama.com/`

### 1. Optional Local LLM Setup (Ollama)
```powershell
ollama pull llama3.2:3b
ollama list
ollama run llama3.2:3b
```
*Expected output:* `llama3.2:3b` appears in `ollama list`, and Ollama serves on `http://localhost:11434`. Type `/bye` to exit the interactive prompt while leaving the Ollama background service running.

### 2. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python run_server.py
```
*What you should see:*
- `pip install` installs FastAPI, SQLAlchemy, Pydantic, Trafilatura, httpx, and pytest without errors.
- `python run_server.py` creates `backend/data/truthlens.db`, seeds 3 sample reports if empty, and logs `Application startup complete.` on port `8000` (accepting both `localhost` IPv6 and `127.0.0.1` IPv4).

### 3. Frontend Setup
Open a second PowerShell terminal:
```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```
*What you should see:*
- `VITE v5.x.x ready` with `Local: http://localhost:5173/`.
- Open `http://localhost:5173` in your browser.

*(Or double-click `START-TRUTHLENS.bat` in the project root to start both servers together.)*

---

## Environment Variables

Configure `backend/.env` (never commit `.env` files and never place API keys in `frontend/.env`):

| Variable | Default | Purpose |
|----------|---------|---------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama endpoint |
| `OLLAMA_MODEL` | `llama3.2:3b` | Local model used for extraction & explanations |
| `NEWS_API_KEY` | *(empty)* | NewsAPI key for live news search & related coverage |
| `TAVILY_API_KEY` | *(empty)* | Optional post-MVP web evidence search key |
| `GOOGLE_FACT_CHECK_API_KEY` | *(empty)* | Optional Google Fact Check Tools API key for Check a Forward |
| `DEMO_MODE` | `true` | Enables curated offline demo datasets when `true` or when `NEWS_API_KEY` is blank |
| `MAX_ARTICLE_LENGTH` | `50000` | Maximum allowed article character length |

**Frontend (`frontend/.env`):**
```env
VITE_API_BASE_URL=/api
```

---

## Demo Mode

TruthLens works completely **without external API keys** when `DEMO_MODE=true` (or when `NEWS_API_KEY` is unset):
1. Open the app at `http://localhost:5173`.
2. Click **"Try a sample article"** or **New Analysis → Samples**.
3. Click **Analyze** (or open a seeded report from **History**).
4. Inspect claim cards, the slide-over Evidence Drawer, Sources Explorer, and Language Analysis.

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/health` | Basic backend health and Demo Mode state |
| `GET` | `/api/health/services` | Database, NewsAPI, and Ollama reachability |
| `GET` | `/api/settings/status` | Safe runtime configuration without secrets |
| `GET` | `/api/news/search?q=...` | Search news articles (supports `sort_by`, `language`, `from_date`) |
| `POST` | `/api/articles/from-url` | Extract article via Trafilatura and start analysis |
| `POST` | `/api/articles/from-text` | Submit pasted article text and start analysis |
| `POST` | `/api/articles/from-sample` | Load a pre-seeded sample report |
| `POST` | `/api/articles/from-search` | Import a search result and start analysis |
| `GET` | `/api/analyses/{id}/status` | Poll 7-step background progress |
| `GET` | `/api/analyses/{id}` | Full analysis payload with claims, sources, language signals |
| `GET` | `/api/analyses/{id}/report` | Full JSON report bundle |
| `GET` | `/api/analyses/{id}/report/markdown` | Downloadable Markdown report |
| `GET` | `/api/history` | List recent analyses |
| `DELETE` | `/api/history` | Clear all local history |
| `DELETE` | `/api/analyses/{id}` | Delete a single analysis |
| `POST` | `/api/forward-check` | Extract up to 3 claims from a pasted forward & query Google Fact Check Tools API |

---

## Database Schema (SQLite)

- **articles**: `id`, `title`, `url`, `source_name`, `source_domain`, `author`, `published_at`, `retrieved_at`, `content`, `content_hash`, `input_method`
- **analyses**: `id`, `article_id` (FK), `status`, `progress_step`, `progress_message`, `overall_assessment`, `overall_confidence`, `emotional_language_score`, `emotional_language_label`, `language_signals_json`, verdict counts, `created_at`, `completed_at`
- **claims**: `id`, `analysis_id` (FK), `claim_number`, `text`, `claim_type`, `importance`, `verdict`, `confidence`, `explanation`
- **sources**: `id`, `analysis_id` (FK), `name`, `domain`, `url`, `credibility_score`, `credibility_label`, `source_type`
- **evidence**: `id`, `claim_id` (FK), `relationship_type`, `snippet`, `source_name`, `source_url`, `source_domain`, `relevance_score`

---

## Testing & Evaluation

Run backend tests:
```powershell
cd backend
python -m pytest -v
```

Run frontend unit tests & production build:
```powershell
cd frontend
npm test
npm run build
```

See [docs/evaluation.md](docs/evaluation.md) for the 30–50 claim evaluation protocol, citation correctness metric, and latency/error tracking framework.

---

## Limitations & Security Notes

- **Not an absolute truth oracle**: TruthLens assists human research and never guarantees truth, nor does it provide legal, medical, or financial advice.
- **Respects access controls**: Trafilatura never bypasses paywalls, logins, CAPTCHAs, or bot restrictions; when extraction is blocked, TruthLens prompts for manual text paste.
- **No fabricated citations**: Sources and snippets are stored only from retrieved coverage or explicitly labeled Demo Mode records.
- **Secret isolation**: API keys stay strictly inside `backend/.env` and are never returned to the browser.

---

## Deployment

Deploy only after all local tests and builds pass (`pytest` and `npm test` + `npm run build`).

### Deployment Options

1. **Option A — Docker Compose (Single Machine / VPS / Local Containers)**
   - Builds the React SPA into Nginx ([frontend/Dockerfile](frontend/Dockerfile)) with `/api` proxied directly to FastAPI ([backend/Dockerfile](backend/Dockerfile)) and persistent SQLite storage in `backend/data`.
   - Command:
     ```powershell
     docker compose up --build
     ```
   - Open `http://localhost:5173` (Nginx frontend) or test `http://localhost:8000/api/health`.

2. **Option B — Single-Host FastAPI Serving Built Frontend (Simplest Cloud Setup)**
   - Build the frontend (`cd frontend && npm run build`) so `frontend/dist/` exists.
   - FastAPI automatically serves `frontend/dist/index.html` at `/` and static assets at `/assets` (from [backend/app/main.py](backend/app/main.py)), while serving `/api/*` endpoints from the same origin (zero CORS issues).
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

3. **Option C — Split Cloud Deployment (Vercel Frontend + Render/Railway Backend)**
   - **Backend (Render / Railway / Fly.io):**
     - Root directory: `backend`
     - Build command: `pip install -r requirements.txt`
     - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
     - Copy variables from [backend/.env.production.example](backend/.env.production.example), setting `APP_ENV=production`, `DEBUG=false`, `DEMO_MODE=true` (recommended for free-tier public portfolios), and `CORS_ORIGINS=https://your-app.vercel.app`.
   - **Frontend (Vercel / Netlify):**
     - Root directory: `frontend`
     - Build command: `npm run build`
     - Output directory: `dist`
     - SPA routing config is included in [frontend/vercel.json](frontend/vercel.json).
     - Set `VITE_API_BASE_URL=https://your-backend.onrender.com/api` (see [frontend/.env.production.example](frontend/.env.production.example)).

### Ollama Hosting Limitations & Cloud LLM Strategy

- **Why Ollama isn't hosted on free cloud tiers:** Running `llama3.2:3b` comfortably requires ~4–8 GB RAM (and ideally a GPU) plus persistent model storage, which exceeds free PaaS containers (typically 512 MB RAM).
- **Recommended portfolio setup:**
  - Keep **local Ollama + `llama3.2:3b`** as your primary full-pipeline demo on your machine (or via Docker Compose pointing to `http://host.docker.internal:11434`).
  - Keep **`DEMO_MODE=true`** on free public cloud hosting so visitors can explore sample articles, search fallbacks, claim extraction, Evidence Drawer, Sources Explorer, and exports reliably without hitting dead model endpoints or rate-limited API keys.
  - **Future cloud adapter hook:** [backend/app/services/llm_provider.py](backend/app/services/llm_provider.py) defines a clean `LLMProvider` protocol (`OllamaProvider` by default) so Gemini or OpenAI adapters can be plugged in later without rewriting the pipeline.

### Post-Deploy Verification

Check your live backend and frontend communication:
```powershell
curl https://your-backend-url/api/health
curl https://your-backend-url/api/health/services
```
Verify:
1. `/api/health` returns `{"status": "healthy", ...}` without exposing any secret keys.
2. Frontend loads cleanly, displays the Demo Mode banner when `DEMO_MODE=true`, and navigates across **History**, **New Analysis**, and **Settings**.
3. Client-side routes (like `/history` or `/how-it-works`) reload cleanly without 404 errors.

---

## Future Improvements

- Optional Tavily web evidence search (`ENABLE_TAVILY=true`) and Google Fact Check Tools API integration (`ENABLE_FACT_CHECK_API=true`).
- Cloud LLM provider adapters (Gemini / OpenAI) implementing `LLMProvider` in `backend/app/services/llm_provider.py`.
- Sentence Transformer + FAISS semantic retrieval and Hugging Face NLI entailment scoring.
- Automated Playwright end-to-end tests alongside backend `pytest` and frontend `vitest`.

---

## Interview Talking Points

1. **Why hybrid LLM + deterministic logic?** LLMs excel at decomposing unstructured prose into atomic checkable statements, while deterministic Python rules prevent opaque or inconsistent verdicts and guarantee traceable confidence scores.
2. **How do you prevent hallucinated citations?** TruthLens never lets the LLM invent URLs or quotes: evidence snippets are extracted verbatim from retrieved coverage, and LLM-generated language examples are verified against the input text before saving.
3. **Why async polling instead of one long HTTP request?** Extraction, LLM inference, and news search can take 10–30+ seconds; persisting step state in SQLite and polling `/status` avoids browser timeouts and survives transient UI refreshes.
4. **How do you degrade gracefully?** Missing NewsAPI keys fall back to Demo Mode; offline Ollama falls back to heuristic sentence extraction and 12-signal stylistic rules; invalid LLM JSON triggers a one-shot repair prompt before fallback.
