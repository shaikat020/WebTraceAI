<p align="center">
  <img src="frontend/public/banner.jpg" alt="WebTrace AI Banner" width="760" />
</p>

# WebTrace AI — Intelligent Web Information Retrieval Agent

Built by **Team TASync** for **AMD AI League – Match 4: Intelligent Web Information Retrieval**.

**Live App:** [https://web-trace-ai.vercel.app/](https://web-trace-ai.vercel.app/)

> **Cold-Start Note:** The hosted backend runs on Render's Free tier with PostgreSQL and headless Playwright Chromium. If the Home Page shows `Backend: Connecting...`, wait ~30–40 seconds for the backend container to wake up until it switches to `Backend: Connected · AI Engine: Ready`.

WebTrace AI accepts natural-language research questions, plans what facts to collect, discovers sources via a modular web search provider (or user-supplied URLs), navigates real webpages with **Playwright (Chromium)** (plus a lightweight `httpx` HTML fallback), extracts facts and verbatim quotes using **Google Gemini**, verifies every quotation word-for-word against the fetched webpage text, runs multi-source analysis, and presents an evidence-grounded answer with interactive inspection and export tools.

---

## Key Capabilities

- **Evidence-Verified Web Retrieval:** Real Playwright Chromium browsing (with low-RAM container optimization & `httpx` fallback), modular DuckDuckGo + Wikipedia search fallback, prompt-injection-isolated extraction, verbatim quote matching, and Trust Score calculation.
- **In-Page Quote Trace (`Trace in Page`):** Highlights verified quotations directly inside the fetched webpage context.
- **Contradiction & Consensus Detector:** Classifies claims across verified sources into **Agreement**, **Contradiction**, **Unique Evidence**, or **Uncertain** without distorting the verification Trust Score.
- **Research Knowledge Graph:** Interactive SVG graph linking Sources, Facts, Claims, Organizations, People, and Dates with type filtering, zoom, and a Node Inspector showing linked quotes.
- **Source Quality Analysis:** Evaluates each browsed source by quality tier (`High Quality`, `Moderate`, `Limited`), primary-source status, author/date metadata, corroboration, and conflicts.
- **Chronological Timeline Extraction:** Extracts explicitly dated events from verified evidence into an ordered timeline.
- **Research Collections & Per-User History:** Multi-user auth with isolated SQLite / PostgreSQL persistence and project collections for organizing research tasks.
- **Follow-Up Research Chat:** Grounded conversational Q&A strictly scoped to the verified evidence collected in the completed task.
- **166-Currency Price Overlay:** Live exchange-rate conversion across 166 currencies overlayed on answers, evidence, and follow-up replies.
- **Audit Report Export (`.md`, `.html`, `PDF`):** One-click export including the answer, Evidence Analysis, Knowledge Graph summary, Timeline, Source Quality, and Citations.
- **Resilient Status & Rate-Limit Protection:** Shared live `Backend` / `AI Engine` health indicator with graceful maintenance mode on the frontend, plus sliding-window RPM pacing and `429` retry/backoff in `gemini_client.py`.

---

## Architecture Overview

```text
User Question (+ Optional URLs & Collection)
   │
   ▼
[1. Plan]       backend/app/agent/planner.py            (Gemini identifies target facts & search queries)
   │
   ▼
[2. Discover]   backend/app/agent/search.py             (Modular SearchProvider: DuckDuckGo + Wikipedia fallback)
   │
   ▼
[3. Browse]     backend/app/agent/browser.py            (Playwright Chromium + httpx fallback + BeautifulSoup4 + SSRF checks)
   │
   ▼
[4. Verify]     backend/app/agent/extractor.py          (Gemini extracts facts + quotes; webpage text isolated as untrusted)
                backend/app/agent/verifier.py           (Verbatim quote check against page text + conflict audit)
   │
   ▼
[5. Analyze]    backend/app/agent/conflict_analyzer.py  (Contradiction & Consensus classification)
                backend/app/agent/knowledge_graph.py    (Sources, facts, claims, orgs, people, dates graph)
                backend/app/agent/source_quality.py     (Authorship, date, primary-source & corroboration tiering)
                backend/app/agent/timeline_extractor.py (Chronological event extraction from dated verified quotes)
   │
   ▼
[6. Answer]     backend/app/agent/answer_generator.py   (Markdown answer grounded strictly in verified evidence)
   │
   ▼
[Orchestrator]  backend/app/services/orchestrator.py    (FastAPI + SSE live progress + SQLite/PostgreSQL + follow-up Q&A)
   │
   ▼
[Dashboard UI]  frontend/src/                           (React + Vite + Tailwind CSS + Lucide + Axios)
```

### Key Backend Modules (`backend/app/`)
- `config.py` — Loads `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_FALLBACK_MODEL`, RPM/retry limits (`GEMINI_RPM_LIMIT`, `GEMINI_RATE_LIMIT_RETRIES`, `GEMINI_RATE_LIMIT_BACKOFF_SECONDS`), page/navigation limits, CORS origins, `DATABASE_PATH`, and optional PostgreSQL `DATABASE_URL`.
- `schemas/research.py` — Pydantic models for tasks, collections, evidence, conflict analysis, knowledge graph, source quality, timeline events, and follow-up messages.
- `services/gemini_client.py` — Official `google-genai` SDK wrapper with structured JSON schemas, sliding-window RPM limiter, model fallback, and `429` retry/backoff.
- `services/storage.py` — Dual SQLite (`backend/data/webtrace.db`) / PostgreSQL (`DATABASE_URL` with `psycopg` and Render SSL normalization) store for users, collections, and research tasks.
- `routes/auth.py` — `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` (PBKDF2-SHA256 passwords + signed HMAC bearer tokens).
- `routes/research.py` — User-scoped endpoints:
  - `GET /api/collections`, `POST /api/collections`, `DELETE /api/collections/{collection_id}`
  - `POST /api/research`, `GET /api/research`, `GET /api/research/{task_id}`, `DELETE /api/research/{task_id}`
  - `PATCH /api/research/{task_id}/collection`
  - `POST /api/research/{task_id}/follow-up`
  - `GET /api/research/{task_id}/events` (SSE stream + polling fallback)
- `routes/health.py` & `routes/currency.py` — `GET /api/health`, `GET /api/currency/rates`, and `GET /api/currency/convert`.

### Key Frontend Modules (`frontend/src/`)
- `pages/` — `HomePage.jsx`, `LoginPage.jsx`, `RegisterPage.jsx`, `ResearchPage.jsx` (with `ResultsErrorBoundary`).
- `components/` — `BackendStatusCard.jsx`, `Sidebar.jsx`, `ResearchForm.jsx`, `ProgressTracker.jsx`, `AnswerPanel.jsx`, `FollowUpChat.jsx`, `EvidenceAnalysisSection.jsx`, `KnowledgeGraphSection.jsx`, `TimelineSection.jsx`, `SourceQualitySection.jsx`, `EvidenceSection.jsx`, `CurrencyConverterBar.jsx`, `Navbars.jsx`, `Footer.jsx`.
- `hooks/` — `useAuth.js`, `useResearch.js`, `useCurrency.js`, `useTheme.js`.
- `utils/exportReport.js` — Generates formatted Markdown (`.md`), standalone HTML (`.html`), and print-ready PDF audit reports.

---

## Windows PowerShell Setup & Run Guide

### 1. Backend Setup

Open PowerShell in `f:\WebTraceAI`:

```powershell
cd f:\WebTraceAI\backend

# Create & activate virtual environment (if not already created)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install Python dependencies
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Install Playwright Chromium browser
.\.venv\Scripts\python.exe -m playwright install chromium

# Create your .env file and add your Gemini API key
Copy-Item .env.example .env
notepad .env
```

In `backend\.env`, replace `your_gemini_api_key_here` with your real Google Gemini API key. Leave `DATABASE_URL` blank locally to use SQLite (`data/webtrace.db`). Never commit `.env` or expose it to the frontend.

### 2. Run Automated Tests

```powershell
# Backend unit & API integration tests (37 tests)
cd f:\WebTraceAI\backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend export tests & production build check
cd f:\WebTraceAI\frontend
node --test tests/exportReport.test.mjs
npm run build
```

Optional live verification scripts (require a valid `GEMINI_API_KEY` and internet access):

```powershell
cd f:\WebTraceAI\backend
.\.venv\Scripts\python.exe tests\verify_gemini.py
.\.venv\Scripts\python.exe tests\verify_e2e_live.py
```

### 3. Run the Backend Server

```powershell
cd f:\WebTraceAI\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Verify health check at `http://127.0.0.1:8000/api/health`.

---

### 4. Frontend Setup (Requires Node.js LTS)

If Node.js is not installed yet on Windows, install it with `winget` (then open a new PowerShell window so `node` and `npm` are on `PATH`):

```powershell
winget install OpenJS.NodeJS.LTS
```

Then install packages and start the Vite dev server:

```powershell
cd f:\WebTraceAI\frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173` in your browser. Vite proxies `/api/*` automatically to `http://127.0.0.1:8000`.

---

## Deployment Architecture (Vercel + Render + PostgreSQL)

- **Frontend (Vercel — [https://web-trace-ai.vercel.app/](https://web-trace-ai.vercel.app/)):**
  - **Root Directory:** `frontend`
  - **Build Command:** `npm run build`, **Output Directory:** `dist`
  - **Environment Variable:** `VITE_API_BASE_URL=https://<your-render-service>.onrender.com`
- **Backend (Render Docker Web Service + Render Managed PostgreSQL):**
  - **Runtime:** `Docker` with **Root Directory** = `backend` using [`backend/Dockerfile`](backend/Dockerfile) (installs `libatomic1`, `ca-certificates`, and `playwright install --with-deps chromium` on `python:3.12-slim`).
  - **Environment Variables:** `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_FALLBACK_MODEL`, `GEMINI_RPM_LIMIT=12`, `MAX_PAGES_PER_TASK=3`, `AUTH_SECRET_KEY`, `DATABASE_URL` *(Render PostgreSQL Internal Database URL)*, and `CORS_ORIGINS=https://web-trace-ai.vercel.app`.
  - Free-tier Render containers have 512 MB RAM; `browser.py` aborts heavyweight images/fonts/media, enforces single-process low-memory Chromium flags, and falls back to `httpx` HTML fetching when needed.

---

<p align="center">
  <img src="frontend/public/logo.png" alt="WebTrace AI Icon" width="44" />
  <br />
  <sub>Built by <strong>Team TASync</strong></sub>
  <br />
  <img src="frontend/public/tasync.png" alt="Team TASync" width="180" />
</p>
