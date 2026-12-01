# Web Research Agent

A web-based AI research assistant built with FastAPI, Gemini, Tavily, HTML, CSS and JavaScript. It streams public agent activity to the browser using Server-Sent Events (SSE).

## Features

- Research topic and depth input
- Gemini-powered research planning and analysis
- Tavily web search and webpage extraction
- Live activity timeline and progress indicators
- Source list with external links
- Markdown report generation and download
- Render Blueprint deployment configuration

The activity timeline shows observable actions and status summaries, not private model chain-of-thought.

## Requirements

- Python 3.11+
- Gemini API key
- Tavily API key

## Local setup

### Windows PowerShell

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `GEMINI_API_KEY` and `TAVILY_API_KEY`.

Run:

```powershell
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000

### macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`, then run:

```bash
uvicorn app.main:app --reload
```

## Tests

```bash
pytest -q
```

## Render deployment

1. Push this project to a GitHub repository.
2. In Render, choose **New → Blueprint** and select the repository.
3. Render reads `render.yaml`.
4. Add `GEMINI_API_KEY` and `TAVILY_API_KEY` as secret environment variables.
5. Deploy and open the generated service URL.

The start command is:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

## Configuration

| Variable | Purpose |
|---|---|
| `GEMINI_API_KEY` | Gemini API credential |
| `TAVILY_API_KEY` | Tavily API credential |
| `GEMINI_MODEL` | Gemini model identifier |
| `MAX_SEARCHES` | Maximum searches per research run |
| `MAX_SOURCES` | Maximum collected sources |
| `MAX_CONTENT_LENGTH` | Maximum characters retained per source |
| `REQUEST_TIMEOUT` | Timeout in seconds for each external operation |

## Important deployment notes

- The starter uses in-memory job queues. Run a single application instance; multiple instances need shared job state such as Redis.
- Reports are written to the local `reports/` directory. Render's ephemeral filesystem can lose them on restart or redeploy. Add persistent disk or object storage for durable report retention.
- A disconnected browser does not cancel the background research job, but the in-memory event queue is not durable.
- Add authentication, per-user quotas, rate limiting, durable job storage and monitoring before exposing this publicly.
- External API calls are bounded by a timeout. For robust cancellation, use an async task queue and provider-supported request cancellation.
- URL validation is basic defense-in-depth. Tavily performs the actual extraction; do not replace it with an unrestricted server-side fetcher.

## Project structure

```text
ai-research-agent/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── models.py
│   └── agent.py
├── static/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── reports/
├── tests/
├── requirements.txt
├── .env.example
├── .gitignore
├── render.yaml
└── README.md
```
