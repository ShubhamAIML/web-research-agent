# Web Research Agent

An AI-powered deep web research assistant built with **FastAPI**, **Google Gemini**, **Tavily Search**, and **Neon PostgreSQL**. It plans research questions, searches the live web concurrently, fills evidence gaps adaptively, streams both its reasoning trace and final report in real time over Server-Sent Events (SSE), and exports citation-backed reports to **PDF**, **Word (`.docx`)**, **Markdown**, **HTML**, and **Plain Text**.

---

## Features

- **Claude / ChatGPT-Style Expandable Thinking Trace**
  - Auto-expands during active research to show a 5-stage progress stepper (`Plan → Search → Read → Analyze → Write`), live streamed Gemini thought summaries (`thought_delta`), planned research questions, executed search queries, discovered source domains, and synthesis highlights.
  - Collapses into a clean summary pill (`Thought for Xs · N searches · M sources`) once complete—click anytime to expand or collapse.
- **Live Token-by-Token Report Streaming**
  - Streams the final structured Markdown report incrementally (`report_delta`) with responsive tables, code blocks, and subtle clickable superscript citation pills (`¹`, `²`) linked to the right-hand **Citations & Sources** sidebar.
- **Concurrent & Adaptive Gap-Driven Search**
  - Runs planned Tavily web searches concurrently (`asyncio.Semaphore(3)`) and, in `Standard` and `Deep` modes, performs an adaptive gap-check (`identify_gaps`) to run targeted follow-up searches if key research questions lack coverage.
- **Depth & Source Quality Controls**
  - **Quick** (up to 3 searches), **Standard** (up to 5 searches), and **Deep** (up to 8 searches) modes.
  - Optional **Filters** drawer for recency (`day`, `week`, `month`, `year`), `include_domains`, and `exclude_domains`.
  - Live **Stop** button (`POST /api/research/{job_id}/cancel`) to cancel an active run cleanly.
- **Multi-Format Report Export**
  - Export finished reports via `POST /api/export` or `GET /api/reports/{report_id}?format=...` as **PDF** (`.pdf`), **Word Document** (`.docx`), **Markdown** (`.md`), **Standalone HTML** (`.html`), **Plain Text** (`.txt`), or **Print / Browser Save PDF**, with subtle superscript numeric citations.
- **Persistent Neon PostgreSQL History (Up to 100 Sessions)**
  - Automatically initializes `research_history` in Neon PostgreSQL, isolates sessions per browser via `X-Client-Id`, caps storage at the latest **100** sessions per client, and loads **20** initially in the sidebar with scroll-triggered **Load 10 more** pagination and skeleton loading states.
  - Gracefully falls back to browser `localStorage` when `DATABASE_URL` is not configured.
- **Dark & Light Mode + Modern UI**
  - Persistent Dark/Light theme switcher, minimal hover-reveal scrollbars, scroll-to-top button, and responsive mobile sidebar drawer.

---

## Architecture Overview

```mermaid
flowchart LR
    UI["Browser UI (HTML / CSS / JS)"] -->|POST /api/research| API["FastAPI Backend"]
    API -->|SSE stream: thinking, search, report_delta| UI
    API --> Agent["ResearchAgent (app/agent.py)"]
    Agent -->|Plan, Gap Check, Analyze, Stream Report| Gemini["Google Gemini API"]
    Agent -->|Concurrent Search & Extract| Tavily["Tavily Search API"]
    Agent -->|Persist latest 100 sessions| Neon["Neon PostgreSQL (app/db.py)"]
    UI -->|POST /api/export| Exporter["Document Exporter (app/export.py)"]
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

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
TAVILY_API_KEY=your_tavily_api_key
DATABASE_URL=postgresql://user:password@ep-xxxx.aws.neon.tech/neondb?sslmode=require

GEMINI_MODEL=gemini-flash-lite-latest
MAX_SEARCHES=8
MAX_SOURCES=20
MAX_RESEARCH_ITERATIONS=2
MAX_HISTORY_ITEMS=100
MAX_CONTENT_LENGTH=12000
REQUEST_TIMEOUT=30
```

### 3. Run Locally

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` in your browser.  
You can verify active configuration and database mode at `http://127.0.0.1:8000/api/config-check`.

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
| `GET /health` | Health check (`{"status": "healthy"}`) |
| `GET /api/config-check` | Returns active model, DB mode (`neon` / `local`), and missing keys |
| `POST /api/research` | Starts a background research job with depth & search filters |
| `GET /api/research/{job_id}/events` | SSE stream for thinking steps, search updates, and report deltas |
| `POST /api/research/{job_id}/cancel` | Cancels an active research job |
| `GET /api/history` | Paginated research history (`limit`, `offset`) scoped by `X-Client-Id` |
| `GET /api/history/{session_id}` | Fetches full saved report, thinking trace, and sources |
| `DELETE /api/history` | Clears saved history for the current `X-Client-Id` |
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
| `MAX_SEARCHES` | `6` (`8` in `render.yaml`) | Maximum web searches per research run |
| `MAX_SOURCES` | `15` (`20` in `render.yaml`) | Maximum collected sources per run |
| `MAX_RESEARCH_ITERATIONS` | `2` | Enables adaptive gap-check search wave when `> 1` |
| `MAX_HISTORY_ITEMS` | `100` | Maximum stored sessions retained per `client_id` |
| `MAX_CONTENT_LENGTH` | `9000` (`12000` in `render.yaml`) | Maximum characters retained per extracted source |
| `REQUEST_TIMEOUT` | `45` (`30` in `render.yaml`) | Timeout in seconds per external API call |

---

## Running Tests

```bash
pytest -v
```

---

## Project Structure

```text
web-research-agent/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI routes, SSE stream, cancel & history endpoints
│   ├── agent.py         # Planning, concurrent/adaptive search, analysis, streaming
│   ├── db.py            # Neon PostgreSQL schema, persistence & 100-item retention
│   ├── export.py        # PDF, DOCX, Markdown, HTML, and TXT document exporter
│   ├── models.py        # Pydantic request & filter validation models
│   └── config.py        # Environment loading and configuration validation
├── static/
│   ├── index.html       # Chat workspace, expandable thinking, filters & export UI
│   ├── style.css        # Dark/Light themes, skeleton loaders & print styles
│   └── app.js           # SSE client, pagination, live streaming & export actions
├── reports/             # Local Markdown report fallback directory
├── tests/
│   ├── test_models.py
│   └── test_export_and_api.py
├── render.yaml
├── requirements.txt
├── .gitignore
└── README.md
```
