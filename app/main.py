import asyncio
import json
import uuid
from collections import OrderedDict
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.agent import ResearchAgent
from app.config import (
    GEMINI_API_KEY, GEMINI_MODEL, MAX_HISTORY_ITEMS, REPORT_DIR, STATIC_DIR, TAVILY_API_KEY, validate_config
)
from app.db import clear_sessions, get_session, init_db, is_db_configured, list_sessions, normalize_client_id
from app.export import render_export
from app.models import ExportRequest, ResearchRequest


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Web Research Agent", version="2.3.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def disable_static_cache(request, call_next):
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store, must-revalidate"
    return response

# In-memory sessions are intended for a single Render instance in this starter version.
# Use Redis/PostgreSQL for multi-instance or durable production sessions.
jobs = OrderedDict()
MAX_JOBS_IN_MEMORY = 100

@app.get("/")
async def home():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.get("/api/config-check")
async def config_check():
    missing = []
    if not GEMINI_API_KEY:
        missing.append("GEMINI_API_KEY")
    if not TAVILY_API_KEY:
        missing.append("TAVILY_API_KEY")
    return {
        "configured": len(missing) == 0,
        "model": GEMINI_MODEL,
        "database": "neon" if is_db_configured() else "local",
        "max_history": MAX_HISTORY_ITEMS,
        "missing": missing,
    }


@app.get("/api/history")
async def get_history(
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    x_client_id: str | None = Header(default=None, alias="X-Client-Id"),
):
    client_id = normalize_client_id(x_client_id)
    try:
        return await list_sessions(client_id, limit=limit, offset=offset)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Could not fetch history: {exc}")


@app.get("/api/history/{session_id}")
async def get_history_item(
    session_id: str,
    x_client_id: str | None = Header(default=None, alias="X-Client-Id"),
):
    try:
        parsed = uuid.UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID")
    client_id = normalize_client_id(x_client_id)
    try:
        item = await get_session(str(parsed), client_id=client_id)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Could not fetch session: {exc}")
    if not item:
        raise HTTPException(status_code=404, detail="History session not found")
    return item


@app.delete("/api/history")
async def delete_history(
    x_client_id: str | None = Header(default=None, alias="X-Client-Id"),
):
    client_id = normalize_client_id(x_client_id)
    try:
        deleted = await clear_sessions(client_id)
        return {"deleted": deleted}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Could not clear history: {exc}")


@app.post("/api/research")
async def start_research(
    request: ResearchRequest,
    x_client_id: str | None = Header(default=None, alias="X-Client-Id"),
):
    try:
        validate_config()
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    client_id = normalize_client_id(x_client_id)
    job_id = str(uuid.uuid4())
    queue = asyncio.Queue()
    cancel_event = asyncio.Event()
    job = {"queue": queue, "done": False, "cancel_event": cancel_event, "task": None}
    jobs[job_id] = job

    while len(jobs) > MAX_JOBS_IN_MEMORY:
        old_id, old_job = next(iter(jobs.items()))
        if not old_job["done"]:
            break
        jobs.pop(old_id, None)

    async def publish(event):
        await queue.put(event)
        if event["event"] in {"completed", "error", "cancelled"}:
            job["done"] = True

    async def execute():
        try:
            agent = ResearchAgent()
            await agent.run(
                request.topic,
                request.depth,
                publish,
                cancel_event=cancel_event,
                time_range=request.time_range,
                include_domains=request.include_domains,
                exclude_domains=request.exclude_domains,
                client_id=client_id,
            )
        except Exception as exc:
            await publish({
                "event": "error",
                "message": "Research failed",
                "data": {"error": str(exc)[:1000]}
            })
        finally:
            job["done"] = True

    job["task"] = asyncio.create_task(execute())
    return {"job_id": job_id, "message": "Research started"}


@app.post("/api/research/{job_id}/cancel")
async def cancel_research(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Research session not found")
    if job["done"]:
        return {"job_id": job_id, "status": "already_finished"}
    job["cancel_event"].set()
    return {"job_id": job_id, "status": "cancelling"}


@app.get("/api/research/{job_id}/events")
async def research_events(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Research session not found")

    async def event_stream():
        queue = job["queue"]
        while True:
            if job["done"] and queue.empty():
                break
            try:
                event = await asyncio.wait_for(queue.get(), timeout=15)
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                if event["event"] in {"completed", "error", "cancelled"}:
                    break
            except asyncio.TimeoutError:
                yield ": keep-alive\n\n"
        yield 'data: {"event":"stream_end"}\n\n'

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive"
        }
    )

@app.get("/api/reports/{report_id}")
async def download_report(
    report_id: str,
    format: str = Query(default="md", pattern="^(md|pdf|docx|doc|html|txt)$"),
):
    try:
        parsed = uuid.UUID(report_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid report ID")
    report_path = REPORT_DIR / f"{parsed}.md"
    markdown_text = ""
    sources = []
    title = f"research-report-{parsed}"

    if report_path.is_file():
        if format == "md":
            return FileResponse(
                report_path,
                media_type="text/markdown",
                filename=f"research-report-{parsed}.md",
            )
        markdown_text = report_path.read_text(encoding="utf-8")
    else:
        db_item = await get_session(str(parsed))
        if not db_item or not db_item.get("report"):
            raise HTTPException(status_code=404, detail="Report not found")
        markdown_text = db_item["report"]
        sources = db_item.get("sources") or []
        title = db_item.get("topic") or title

    content, media_type, filename = render_export(
        format, title, markdown_text, sources
    )
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/export")
async def export_report(request: ExportRequest):
    try:
        sources = [s.model_dump() for s in request.sources]
        content, media_type, filename = render_export(
            request.format, request.title, request.markdown, sources
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
