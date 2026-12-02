# Web Research Agent

> **Built from Scratch — Zero Agent Frameworks:** No LangChain, LangGraph, CrewAI, LlamaIndex, or AutoGen. The entire multi-stage agentic pipeline (planning, concurrent web search, adaptive gap analysis, evidence synthesis, citation mapping, and real-time thought/report SSE streaming) is custom-built in pure Python using `asyncio` and the official `google-genai` & `tavily-python` SDKs, paired with a FastAPI backend and a vanilla HTML/CSS/JS frontend.

An AI-powered deep web research assistant built with **FastAPI**, **Google Gemini**, **Tavily Search**, and **Neon PostgreSQL**. It plans research questions, searches the live web concurrently, fills evidence gaps adaptively, streams both its reasoning trace and final report in real time over Server-Sent Events (SSE), syncs and merges research history across devices, and exports citation-backed reports to **PDF**, **Word (`.docx`)**, **Markdown**, **HTML**, and **Plain Text**.

---

## Video Demo

[![Watch Web Research Agent Demo on YouTube](https://img.youtube.com/vi/_lA60A84-Qc/hqdefault.jpg)](https://youtu.be/_lA60A84-Qc)

Watch the full walkthrough on YouTube: [https://youtu.be/_lA60A84-Qc](https://youtu.be/_lA60A84-Qc)

---

## Features

- **Claude / ChatGPT-Style Expandable Thinking Trace**
  - Auto-expands during active research to show a 5-stage progress stepper (`Plan → Search → Read → Analyze → Write`), live streamed Gemini thought summaries (`thought_delta`), planned research questions, executed search queries, discovered source domains, and synthesis highlights.
  - Automatically collapses once thinking finishes (`Thought for Xs · N searches · M sources`) so the streamed report takes focus—click anytime to expand or collapse.
- **Live Token-by-Token Report Streaming, Selective Visuals & Prompt Copy**
  - Streams structured Markdown reports incrementally (`report_delta`) with responsive tables, code blocks, **Mermaid diagrams** (for workflows, architectures, timelines, ER/state models), and interactive **Chart.js graphs** (when verified numeric data makes visual comparison helpful), plus clickable superscript citation pills linked to the right-hand **Citations & Sources** sidebar.
  - Quick copy button directly on your user prompt bubble as well as full Markdown copy on the report toolbar.
- **Concurrent & Adaptive Gap-Driven Search**
  - Runs planned Tavily web searches concurrently (`asyncio.Semaphore(3)`) and, in `Standard` and `Deep` modes, performs an adaptive gap-check (`identify_gaps`) to run targeted follow-up searches if key research questions lack coverage.
- **Depth, Filters & Randomized Inspiration Prompts**
  - **Quick** (up to 3 searches), **Standard** (up to 5 searches), and **Deep** (up to 8 searches) modes aligned on a single responsive composer row on desktop and mobile.
  - Optional **Filters** drawer for recency (`day`, `week`, `month`, `year`), `include_domains`, and `exclude_domains`.
  - **105 randomized example topics** on the home screen with a **Shuffle** button.
  - Live **Stop** button (`POST /api/research/{job_id}/cancel`) to cancel an active run cleanly.
- **Cross-Device Sync Key & Union History Merge**
  - Each browser automatically generates a unique `Sync Key` (`X-Client-Id`) saved in `localStorage` and synced to Neon PostgreSQL—reopening the same browser keeps your key and history intact.
  - Built-in **Cross-Device Sync Key** modal + **`i` info guide** explaining key behavior, multi-device union merge (`POST /api/history/merge`), repeat-topic preservation, and key rotation.
  - When applying a Sync Key from another device with **Merge** enabled (default), both devices' histories are **combined (union)** without losing existing sessions—even duplicate topics from separate runs remain preserved individually with timestamps.
- **History Search, Shimmer Loading, Delete Confirmation & Session Persistence**
  - Real-time sidebar history search (`?q=...`), lazy pagination (**20** initially + **Load 10 more** up to **100** sessions per Sync Key), matching shimmer loading skeletons for both the history list and saved reports, and an in-app confirmation modal before deleting a session or clearing history.
  - Refreshing the browser automatically restores your active view (Home or the open research report via `sessionStorage`), and saved reports can be shared via read-only `/report/{report_id}` links.
- **Multi-Format Report Export**
  - Export finished reports via `POST /api/export` or `GET /api/reports/{report_id}?format=...` as **PDF** (`.pdf`), **Word Document** (`.docx`), **Markdown** (`.md`), **Standalone HTML** (`.html`), **Plain Text** (`.txt`), or **Print / Browser Save PDF**.
- **Built-In Rate Limiting**
  - Protects Gemini and Tavily quotas using a sliding-window IP rate limiter (`app/rate_limit.py`, default **5 research runs/hour**, configurable via environment variables).
- **Dark & Light Mode + Adaptive Responsive Design**
  - Persistent Dark/Light theme switcher, adaptive laptop/desktop layout widths, sticky `Citations & Sources` sidebar, compact mobile filters & composer bar, custom vector app logo (`static/logo.svg`), scroll-to-top button, mobile sidebar drawer, and responsive developer footer.

---

## How Cross-Device Sync Key Works

Every browser instance receives its own random Sync Key (`researchai_client_id` in `localStorage`) on first visit:

1. **Same Browser Persistence**: Reopening the same browser on the same site URL keeps your active Sync Key and automatically reloads your saved Neon PostgreSQL sessions.
2. **When Keys Change**: Clearing browser site data, opening an Incognito/Private window, or switching browsers/domains creates a new key—save a copy of your Sync Key (`Cross-Device Sync Key → Copy`) to restore your history anytime.
3. **Union Merge Across Devices**: Paste your Sync Key onto a second device (e.g., phone or laptop) and click **Apply Sync Key**. With **Merge this device's existing history** checked (default), sessions from both devices and offline browser storage are combined via `POST /api/history/merge`, while identical topics from different runs stay preserved separately by unique session ID and timestamp.
4. **What `New Random Key` Does**:
   - **With Merge checked**: Rotates your key by moving your existing history onto a fresh private key and detaching the old key (ideal if a shared key was exposed).
   - **With Merge unchecked**: Opens a clean, blank workspace on a new key while leaving your previous history intact under the old key.
5. **Retention Limit**: Up to the latest **100** sessions are retained per Sync Key (`MAX_HISTORY_ITEMS`).

---

## Architecture Overview

```text
Browser UI (HTML / CSS / JS)
  ├── POST /api/research ──▶ Sliding-Window Rate Limiter (app/rate_limit.py)
  │                              └── ResearchAgent (app/agent.py)
  │                                    ├── Google Gemini API (Plan, Gap Check, Analyze, Stream Report)
  │                                    ├── Tavily Search API (Concurrent Search & Extract)
  │                                    └── Neon PostgreSQL (app/db.py, latest 100 sessions)
  ├── GET  /api/research/{job_id}/events ──▶ SSE Stream (thinking, search, report_delta)
  ├── POST /api/history/merge & /api/history ──▶ Neon PostgreSQL / localStorage Sync
  └── POST /api/export ──▶ Document Exporter (app/export.py)
```

---

## Requirements

- **Python 3.11+**
- **Gemini API Key** (`GEMINI_API_KEY`)
- **Tavily API Key** (`TAVILY_API_KEY`)
- **Neon PostgreSQL URL** (`DATABASE_URL`, optional—falls back to local browser storage if omitted)

---

## Local Setup

### 1. Clone & Create Virtual Environment

**Windows PowerShell:**
```powershell
git clone https://github.com/ShubhamAIML/web-research-agent.git
cd web-research-agent
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
git clone https://github.com/ShubhamAIML/web-research-agent.git
cd web-research-agent
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` (or create `.env` in the project root):

```env
GEMINI_API_KEY=your_gemini_api_key
TAVILY_API_KEY=your_tavily_api_key
DATABASE_URL=postgresql://user:password@ep-xxxx.aws.neon.tech/neondb?sslmode=require

GEMINI_MODEL=gemini-flash-lite-latest
GEMINI_API_VERSION=v1beta
MAX_SEARCHES=8
MAX_SOURCES=20
MAX_RESEARCH_ITERATIONS=2
MAX_HISTORY_ITEMS=100
MAX_CONTENT_LENGTH=12000
REQUEST_TIMEOUT=30
RATE_LIMIT_MAX_REQUESTS=5
RATE_LIMIT_WINDOW_SECONDS=3600
```

### 3. Run Locally

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` in your browser.  
Verify active configuration, rate limits, and database mode at `http://127.0.0.1:8000/api/config-check`.

---

## Neon PostgreSQL Setup (Free Persistent History)

1. Create a free project at [neon.tech](https://neon.tech).
2. Click **Connect** and copy the PostgreSQL connection string (`postgresql://...`).
3. Add it as `DATABASE_URL` in `.env` (locally) or in **Render → Environment**.
4. On startup, `app/db.py` automatically creates the `research_history` table and index—no manual migrations required.

---

## Render Deployment

1. Push this repository to GitHub.
2. In Render, choose **New → Blueprint** and select the repository (`render.yaml` is pre-configured).
3. Add the following secret environment variables in Render:
   - `GEMINI_API_KEY`
   - `TAVILY_API_KEY`
   - `DATABASE_URL` (your Neon PostgreSQL connection string)
4. Deploy and open the generated URL.

Start command used by Render:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

---

## API Endpoints

| Method & Path | Description |
|---|---|
| `GET /` | Serves the Web Research Agent single-page UI |
| `GET /report/{report_id}` | Opens the UI directly to a shared read-only report |
| `GET /health` | Health check (`{"status": "healthy"}`) |
| `GET /api/config-check` | Returns active model, DB mode (`neon` / `local`), rate limits, and missing keys |
| `POST /api/research` | Starts a background research job with depth, filters & rate-limit enforcement |
| `GET /api/research/{job_id}/events` | SSE stream for thinking steps, search updates, and report deltas |
| `POST /api/research/{job_id}/cancel` | Cancels an active research job |
| `GET /api/history` | Paginated & searchable research history (`limit`, `offset`, `q`) scoped by `X-Client-Id` |
| `GET /api/history/{session_id}` | Fetches full saved report, thinking trace, and sources |
| `POST /api/history/merge` | Unions history from `source_client_id` & `local_sessions` into the target `X-Client-Id` |
| `DELETE /api/history/{session_id}` | Deletes a single saved history session for the current `X-Client-Id` |
| `DELETE /api/history` | Clears saved history for the current `X-Client-Id` |
| `GET /api/public/reports/{report_id}` | Public read-only JSON payload for shared report links |
| `POST /api/export` | Exports any report payload to `pdf`, `docx`, `md`, `html`, or `txt` |
| `GET /api/reports/{report_id}` | Downloads a saved report (`?format=md\|pdf\|docx\|doc\|html\|txt`) |

---

## Configuration Reference

| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | — | Google Gemini API key (required) |
| `TAVILY_API_KEY` | — | Tavily Search API key (required) |
| `DATABASE_URL` | `""` | Neon / PostgreSQL connection string for persistent history |
| `GEMINI_MODEL` | `gemini-flash-lite-latest` | Gemini model identifier |
| `GEMINI_API_VERSION` | `v1beta` | Gemini API version passed to `google-genai` |
| `MAX_SEARCHES` | `6` (`8` in `render.yaml`) | Maximum web searches per research run |
| `MAX_SOURCES` | `15` (`20` in `render.yaml`) | Maximum collected sources per run |
| `MAX_RESEARCH_ITERATIONS` | `2` | Enables adaptive gap-check search wave when `> 1` |
| `MAX_HISTORY_ITEMS` | `100` | Maximum stored sessions retained per `client_id` |
| `MAX_CONTENT_LENGTH` | `9000` (`12000` in `render.yaml`) | Maximum characters retained per extracted source |
| `REQUEST_TIMEOUT` | `45` (`30` in `render.yaml`) | Timeout in seconds per external API call |
| `RATE_LIMIT_MAX_REQUESTS` | `5` | Maximum research runs per IP within `RATE_LIMIT_WINDOW_SECONDS` |
| `RATE_LIMIT_WINDOW_SECONDS` | `3600` | Rate-limiter sliding window duration in seconds (default 1 hour) |

---

## Running Tests

```bash
python -m pytest -v
```

---

## Project Structure

```text
web-research-agent/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI routes, SSE stream, merge/history/share & rate limits
│   ├── agent.py         # Planning, concurrent/adaptive search, analysis, streaming
│   ├── db.py            # Neon PostgreSQL schema, union merge & 100-item retention
│   ├── export.py        # PDF, DOCX, Markdown, HTML, and TXT document exporter
│   ├── models.py        # Pydantic request, merge & filter validation models
│   ├── rate_limit.py    # Sliding-window per-IP rate limiter
│   └── config.py        # Environment loading and configuration validation
├── static/
│   ├── index.html       # Chat workspace, sync/info/delete modals, filters & footer UI
│   ├── style.css        # Dark/Light themes, responsive mobile layout & print styles
│   ├── app.js           # SSE client, Mermaid & Chart.js visuals, prompt copy, sync merge & export
│   └── logo.svg         # Custom vector app logo & favicon
├── reports/             # Local Markdown report fallback directory
├── tests/
│   ├── test_models.py
│   └── test_export_and_api.py
├── .env.example
├── render.yaml
├── requirements.txt
├── .gitignore
└── README.md
```
