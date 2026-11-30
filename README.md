# WebTrace AI — Intelligent Web Information Retrieval Agent

Built for **AMD AI League – Match 4: Intelligent Web Information Retrieval**.

WebTrace AI accepts natural-language research questions, plans what facts to collect, discovers sources via a modular web search provider (or uses user-supplied URLs), navigates real webpages with **Playwright (Chromium)**, extracts facts and verbatim quotes using **Google Gemini**, verifies every quotation against the actual webpage text, and presents an evidence-grounded answer with clickable citations.

---

## Architecture Overview

```text
User Question (+ Optional URLs)
   │
   ▼
[1. Planner]           backend/app/agent/planner.py         (Gemini identifies target facts & search queries)
   │
   ▼
[2. Search / URLs]     backend/app/agent/search.py          (Modular SearchProvider: DuckDuckGo Lite + Wikipedia fallback)
   │
   ▼
[3. Browser]           backend/app/agent/browser.py         (Playwright Chromium + BeautifulSoup4 + URL safety checks)
   │
   ▼
[4. Extractor]         backend/app/agent/extractor.py       (Gemini extracts facts + quotes; webpage text isolated as untrusted)
   │
   ▼
[5. Verifier]          backend/app/agent/verifier.py        (Verbatim quote check against page text + Gemini conflict audit)
   │
   ▼
[6. Answer Generator]  backend/app/agent/answer_generator.py (Markdown answer grounded strictly in verified evidence)
   │
   ▼
[7. Orchestrator/API]  backend/app/services/orchestrator.py  (FastAPI + SSE live progress + SQLite history)
   │
   ▼
[8. Dashboard UI]      frontend/src/                        (React + Vite + Tailwind CSS + Lucide + Axios)
```

### Key Backend Modules (`backend/app/`)
- `config.py` — Loads `GEMINI_API_KEY`, `GEMINI_MODEL`, page/navigation limits, CORS origins, and SQLite path from `backend/.env`.
- `schemas/research.py` — Pydantic request/response schemas (`ResearchRequest`, `EvidenceItem`, `SourceSummary`, `ProgressEvent`, `ResearchTaskResponse`).
- `services/gemini_client.py` — Official `google-genai` SDK wrapper with structured JSON schema support.
- `services/storage.py` — SQLite persistence (`backend/data/webtrace.db`) for research history.
- `routes/auth.py` — `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` (PBKDF2-SHA256 passwords + signed HMAC bearer tokens).
- `routes/health.py` & `routes/research.py` — `GET /api/health`, plus user-scoped `POST /api/research`, `GET /api/research`, `GET /api/research/{task_id}`, `DELETE /api/research/{task_id}`, and `GET /api/research/{task_id}/events` (SSE).
- `routes/currency.py` — `GET /api/currency/rates` & `GET /api/currency/convert` (166 world currencies via ExchangeRate-API).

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

In `backend\.env`, replace `your_gemini_api_key_here` with your real Google Gemini API key. Never commit `.env` or expose it to the frontend.

### 2. Test Backend Stages

```powershell
cd f:\WebTraceAI\backend

# Run automated backend unit & API workflow tests
.\.venv\Scripts\python.exe -m pytest -v

# After adding GEMINI_API_KEY to .env, verify live Gemini connectivity:
.\.venv\Scripts\python.exe tests\verify_gemini.py

# Verify full live research pipeline against Python.org:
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

Open `http://localhost:5173` in your browser. Vite proxies `/api/*` automatically to `http://127.0.0.1:8000`.

---

## Deployment Notes (Vercel + Render)

- **Frontend (Vercel):**
  - Root directory: `frontend`
  - Build command: `npm run build`, Output directory: `dist`
  - Environment variable: `VITE_API_BASE_URL=https://your-backend-url.onrender.com`
- **Backend (Render) — Important Playwright/Chromium Limitation:**
  - Render's standard native Python buildpack **does not include Chromium system shared libraries** (`libnss3`, `libgbm1`, `libatk`, etc.) and may fail to launch Playwright Chromium at runtime unless you deploy with **Docker**.
  - Recommended Render setup: deploy `backend/` as a **Docker Web Service** using the included [backend/Dockerfile](file:///f:/WebTraceAI/backend/Dockerfile) (which runs `python -m playwright install --with-deps chromium` on `python:3.12-slim`), and set `GEMINI_API_KEY`, `GEMINI_MODEL`, and `CORS_ORIGINS` in Render's environment variables.
  - Free-tier Render instances have limited RAM (512 MB), and headless Chromium can use 200–350 MB per browser context; keep `MAX_PAGES_PER_TASK` small (3–5) and launch one browser context per page sequentially as implemented in `browser.py`.
