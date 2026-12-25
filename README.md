<p align="center">
  <img src="frontend/public/banner.jpg" alt="WebTrace AI — Intelligent Web Information Retrieval Agent" width="760" />
</p>

<h1 align="center">WebTrace AI</h1>

<p align="center">
  <strong>Evidence-Verified Intelligent Web Information Retrieval Agent</strong><br />
  Built by <strong>Team TASync</strong> for <strong>AMD AI League – Match 4: Intelligent Web Information Retrieval</strong>
</p>

<p align="center">
  <strong>AMD AI League Hackathon Certificate:</strong> <em>https://lablab.build/u/@md_tahsin_azad_shaikat399/ai-hackathons/amd-lablab-ai-academy-challenge/certificate</em>
</p>

<p align="center">
  <a href="https://web-trace-ai.vercel.app/"><img src="https://img.shields.io/badge/Live%20Demo-web--trace--ai.vercel.app-4F46E5?style=for-the-badge&logo=vercel&logoColor=white" alt="Live Demo" /></a>
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React%20%2B%20Vite-Tailwind%20CSS-38BDF8?style=for-the-badge&logo=react&logoColor=white" alt="React + Vite" />
  <img src="https://img.shields.io/badge/Playwright-Chromium-2EAD33?style=for-the-badge&logo=playwright&logoColor=white" alt="Playwright" />
  <img src="https://img.shields.io/badge/Tests-38%20Backend%20%7C%20Build%20Green-10B981?style=for-the-badge" alt="Tests Passing" />
</p>

---

## Live Application

- **Live Web App:** **[https://web-trace-ai.vercel.app/](https://web-trace-ai.vercel.app/)**
- **Repository:** **[https://github.com/shaikat020/WebTraceAI](https://github.com/shaikat020/WebTraceAI)**

> **Live Status Indicator:** The Home Page displays a live `Backend` & `AI Engine` status badge (`Backend: Connected · AI Engine: Ready` when active, or `Connecting...` / `Under Maintenance` while waking up).

---

## Problem & Motivation

Standard LLM search wrappers often suffer from three failure modes when retrieving live web information:
1. **Hallucinated Values & Citations:** Guessing prices, dates, or specs from pre-training memory or citing unreachable links.
2. **Shallow Link Dumps:** Returning a pile of generic links instead of extracting the exact requested answer.
3. **Blind Aggregation:** Failing to detect when different sources contradict each other, disagree across time periods, or lack verification.

**WebTrace AI** solves this with a fail-closed, verification-first pipeline: every claim is extracted from live fetched webpages, verified word-for-word against source text, cross-checked for consensus or contradiction, and presented with clickable in-page proof.

---

## Key Features

| Capability | What It Does |
|---|---|
| **Live Web Navigation** | Uses **Playwright Chromium** (with low-memory optimization and automatic `httpx` HTML fallback) plus modular DuckDuckGo & Wikipedia search discovery and SSRF URL safety checks. |
| **Verbatim Quote Verification & Trust Score** | Confirms every extracted quotation word-for-word against the fetched webpage text before computing a transparent verification **Trust Score**. |
| **In-Page Quote Trace (`Trace in Page`)** | Opens a modal highlighting the exact verified quotation inside its original webpage paragraph context. |
| **Contradiction & Consensus Detector** | Compares verified claims across sources and classifies them into **Agreement**, **Contradiction**, **Unique Evidence**, or **Uncertain** without distorting the verification Trust Score. |
| **Research Knowledge Graph** | Interactive SVG graph connecting **Sources**, **Facts**, **Claims**, **Organizations**, **People**, and **Dates** with type filters, zoom controls, and a clickable Node Inspector. |
| **Source Quality Analysis** | Evaluates visited sources on quality tier (`High Quality`, `Moderate`, `Limited`), primary-source status, author/publication metadata, corroboration, and conflicts. |
| **Chronological Timeline Extraction** | Builds an ordered timeline strictly from explicitly dated events found in verified quotations. |
| **Follow-Up Research Chat** | Lets users ask follow-up questions strictly scoped to the verified evidence already gathered in the completed session. |
| **Research Collections & Per-User Isolation** | Multi-user PBKDF2-SHA256 + HMAC authentication with private per-user history and project Collections. |
| **166-Currency Price Overlay** | Detects prices across answers, evidence, and follow-up replies and overlays live local currency equivalents across 166 currencies. |
| **Audit Report Export (`.md`, `.html`, `PDF`)** | One-click downloadable reports containing the verified answer, Evidence Analysis, Knowledge Graph summary, Timeline, Source Quality, and Citations. |
| **Production Resilience** | Sliding-window Gemini RPM pacing with `429` retry/fallback, graceful frontend maintenance-mode guards, and dual SQLite / PostgreSQL persistence. |

---

## 6-Stage Verification Pipeline

```text
User Question (+ Optional Target URLs & Collection)
   │
   ▼
[1. Plan]       backend/app/agent/planner.py            → Breaks request into target facts & search queries
   │
   ▼
[2. Discover]   backend/app/agent/search.py             → Modular search (DuckDuckGo + Wikipedia fallback) & URL validation
   │
   ▼
[3. Browse]     backend/app/agent/browser.py            → Playwright Chromium + httpx fallback + metadata & link extraction
   │
   ▼
[4. Verify]     backend/app/agent/extractor.py          → Prompt-injection-isolated fact & quote extraction
                backend/app/agent/verifier.py           → Exact verbatim quote matching against source text
   │
   ▼
[5. Analyze]    backend/app/agent/conflict_analyzer.py  → Contradiction & Consensus classification
                backend/app/agent/knowledge_graph.py    → Entity & claim relationship graph
                backend/app/agent/source_quality.py     → Authorship, recency & corroboration scoring
                backend/app/agent/timeline_extractor.py → Chronological timeline of dated facts
   │
   ▼
[6. Answer]     backend/app/agent/answer_generator.py   → Direct, citation-backed answer (refuses if unverified)
   │
   ▼
[Orchestrator]  backend/app/services/orchestrator.py    → FastAPI SSE streaming, polling fallback, PostgreSQL/SQLite & Follow-up Chat
```

---

## Tech Stack

- **Backend:** Python 3.12, FastAPI, Uvicorn, Pydantic v2, Playwright (Chromium), BeautifulSoup4, `httpx`, `google-genai`, `psycopg[binary]` (PostgreSQL) & `sqlite3`
- **Frontend:** React 18, Vite, Tailwind CSS, Lucide React, Axios, EventSource (SSE)
- **Deployment:** Vercel (Frontend), Render Docker Web Service + Render Managed PostgreSQL (Backend)

---

## Quick Guide for Judges (Testing the Live App)

1. Open **[https://web-trace-ai.vercel.app/](https://web-trace-ai.vercel.app/)** and confirm the status badge shows **`Backend: Connected · AI Engine: Ready`**.
2. Click **Create Free Account** (or **Sign In**) to enter your private dashboard.
3. Optional: Create a project folder under **Collections** (`+ New`) in the sidebar.
4. Click a starter prompt such as **Cloud Platform Pricing** (or enter any natural-language question + optional URLs) and click **Start Research**.
5. Watch the live 6-stage progress tracker (`Plan → Discover → Browse → Verify → Analyze → Answer`), then inspect:
   - **Verified Research Answer** + **Trust Score** + **`.md` / `.html` / `PDF`** exports
   - **Follow-Up Research Chat**
   - **Evidence Analysis (Contradiction & Consensus)**
   - **Research Knowledge Graph** (click any node to inspect linked verified quotes)
   - **Chronological Timeline** & **Source Quality Analysis**
   - **Supporting Evidence & Quotations** → click **`Trace in Page`** on any card

---

## Project Structure

```text
WebTraceAI/
├── backend/
│   ├── app/
│   │   ├── agent/          # planner, search, browser, extractor, verifier, conflict_analyzer,
│   │   │                   # knowledge_graph, source_quality, timeline_extractor, answer_generator
│   │   ├── routes/         # auth, health, research, currency
│   │   ├── schemas/        # Pydantic request/response contracts
│   │   ├── services/       # orchestrator, gemini_client, storage (SQLite/PostgreSQL), auth, currency
│   │   ├── config.py       # Settings & env configuration
│   │   └── main.py         # FastAPI app & lifespan initialization
│   ├── tests/              # 38 automated unit & API integration tests + live verification scripts
│   ├── Dockerfile          # Production Docker image (Python 3.12 + Playwright Chromium)
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── public/             # logo.png, favicon.png, banner.jpg, tasync.png
│   ├── src/
│   │   ├── components/     # Dashboard UI, Graph, Timeline, Evidence, Status, Currency & Navbars
│   │   ├── hooks/          # useAuth, useResearch, useCurrency, useTheme
│   │   ├── pages/          # HomePage, LoginPage, RegisterPage, ResearchPage
│   │   ├── services/       # Axios API client & SSE URL helpers
│   │   └── utils/          # exportReport.js (.md / .html / PDF), currencyFormat.js
│   └── tests/              # Export utility tests
└── README.md
```

---

## API Overview

| Method & Endpoint | Purpose |
|---|---|
| `GET` / `HEAD` `/api/health` | Service health & AI readiness status (safe for uptime monitors) |
| `POST` `/api/auth/register` · `/login` · `GET /me` | User registration, login, and session verification |
| `GET` / `POST` `/api/collections`, `DELETE /api/collections/{id}` | Manage per-user research collections |
| `POST` / `GET` `/api/research`, `GET` / `DELETE /api/research/{id}` | Create, list, fetch, and delete user research tasks |
| `PATCH` `/api/research/{id}/collection` | Assign or unassign a task's collection |
| `POST` `/api/research/{id}/follow-up` | Ask grounded follow-up questions on a completed task |
| `GET` `/api/research/{id}/events` | Real-time SSE progress stream (with polling fallback) |
| `GET` `/api/currency/rates` · `/api/currency/convert` | Live 166-currency exchange rates |

---

## Local Setup & Verification

### 1. Backend

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment (`source .venv/bin/activate` on Linux/macOS, or `.\.venv\Scripts\Activate.ps1` on Windows PowerShell), then install dependencies and Playwright Chromium:

```bash
pip install -r requirements.txt
python -m playwright install chromium
cp .env.example .env
```

Set `GEMINI_API_KEY` in `backend/.env` (leave `DATABASE_URL` empty locally to use SQLite at `backend/data/webtrace.db`). Start the backend:

```bash
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. Vite automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.

### 3. Automated Tests & Build

```bash
# Backend suite (38 tests)
cd backend
python -m pytest -v

# Frontend export tests & production bundle
cd frontend
node --test tests/exportReport.test.mjs
npm run build
```

---

## Deployment Notes (Vercel + Render + PostgreSQL)

- **Frontend (Vercel):** Root Directory `frontend`, Build Command `npm run build`, Output Directory `dist`, Env Var `VITE_API_BASE_URL=https://<your-render-service>.onrender.com`.
- **Backend (Render Docker):** Language `Docker`, Root Directory `backend` ([`backend/Dockerfile`](backend/Dockerfile)). Set `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_FALLBACK_MODEL`, `GEMINI_RPM_LIMIT=12`, `MAX_PAGES_PER_TASK=3`, `AUTH_SECRET_KEY`, `DATABASE_URL` (Render PostgreSQL Internal Database URL), and `CORS_ORIGINS=https://web-trace-ai.vercel.app`.

---

<p align="center">
  <img src="frontend/public/logo.png" alt="WebTrace AI" width="44" />
  <br />
  <sub>Built with care by <strong>Team TASync</strong></sub>
  <br />
  <img src="frontend/public/tasync.png" alt="Team TASync" width="180" />
</p>
