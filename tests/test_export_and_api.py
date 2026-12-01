import asyncio
import io
import zipfile
import pytest
from fastapi import HTTPException

from app.agent import ResearchAgent, extract_domain, summarize_analysis_highlights, valid_public_web_url
from app.config import MAX_HISTORY_ITEMS
from app.db import normalize_client_id, normalize_database_url
from app.export import parse_markdown_blocks, render_export
from app.main import (
    cancel_research,
    config_check,
    delete_history,
    export_report,
    get_history,
    get_history_item,
    health,
    home,
    jobs,
)
from app.models import ExportRequest, ExportSourceItem

SAMPLE_MD = """# Executive Summary

The sub-50,000 ₹ smartphone market in India is competitive [S1].

> **Note:** Prices vary during seasonal sales.

## Comparison Table

| Device | Price | Chipset |
| --- | --- | --- |
| OnePlus 13R | ₹42,999 | Snapdragon 8 Gen 3 |
| Pixel 9a | ₹49,999 | Tensor G4 |

## Key Takeaways

- Fast charging up to `120W`
- Better **telephoto** sensors

1. Check bank offers
2. Verify update policy

```python
print("hello")
```
"""

SAMPLE_SOURCES = [
    {"id": "S1", "title": "India Smartphone Roundup", "url": "https://example.com/phones"}
]


def test_parse_markdown_blocks():
    blocks = parse_markdown_blocks(SAMPLE_MD)
    types = [b["type"] for b in blocks]
    assert "heading" in types
    assert "blockquote" in types
    assert "table" in types
    assert "ul" in types
    assert "ol" in types
    assert "code" in types


def test_render_export_formats():
    pdf_bytes, pdf_mime, pdf_name = render_export("pdf", "Top Phones ₹50k", SAMPLE_MD, SAMPLE_SOURCES)
    assert pdf_mime == "application/pdf"
    assert pdf_name.endswith(".pdf")
    assert pdf_bytes.startswith(b"%PDF")

    docx_bytes, docx_mime, docx_name = render_export("docx", "Top Phones ₹50k", SAMPLE_MD, SAMPLE_SOURCES)
    assert "wordprocessingml.document" in docx_mime
    assert docx_name.endswith(".docx")
    with zipfile.ZipFile(io.BytesIO(docx_bytes)) as zf:
        assert "word/document.xml" in zf.namelist()

    doc_bytes, _, doc_name = render_export("doc", "Top Phones", SAMPLE_MD, SAMPLE_SOURCES)
    assert doc_name.endswith(".docx")
    assert len(doc_bytes) > 500

    md_bytes, md_mime, md_name = render_export("md", "Top Phones", SAMPLE_MD, SAMPLE_SOURCES)
    assert "markdown" in md_mime
    assert md_name.endswith(".md")
    assert b"# Sources" in md_bytes
    assert b"[S1]" not in md_bytes
    assert b"[1]" in md_bytes
    assert b"1. [India Smartphone Roundup]" in md_bytes

    html_bytes, html_mime, html_name = render_export("html", "Top Phones", SAMPLE_MD, SAMPLE_SOURCES)
    assert "text/html" in html_mime
    assert html_name.endswith(".html")
    assert b"<table>" in html_bytes
    assert b'<sup class="cite">1</sup>' in html_bytes

    txt_bytes, txt_mime, txt_name = render_export("txt", "Top Phones", SAMPLE_MD, SAMPLE_SOURCES)
    assert "text/plain" in txt_mime
    assert txt_name.endswith(".txt")
    assert b"OnePlus 13R" in txt_bytes


def _run(coro):
    try:
        while True:
            coro.send(None)
    except StopIteration as done:
        return done.value


def test_api_endpoints():
    home_res = _run(home())
    html_text = home_res.path.read_text(encoding="utf-8")
    assert "Web Research Agent" in html_text
    assert "thinkingAccordion" in html_text
    assert "themeToggle" in html_text
    assert "stopResearchBtn" in html_text
    assert "filterDrawer" in html_text
    assert "scrollTopBtn" in html_text
    assert "loadMoreHistoryBtn" in html_text
    assert "sessionSkeleton" in html_text
    assert "threadBottomBar" not in html_text
    assert "sourceStripWrap" not in html_text
    assert 'data-depth="quick"' in html_text
    assert 'data-depth="deep"' in html_text

    assert _run(health()) == {"status": "healthy"}
    cfg = _run(config_check())
    assert cfg["model"] == "gemini-flash-lite-latest"
    assert cfg["max_history"] == MAX_HISTORY_ITEMS == 100
    assert "database" in cfg
    assert "configured" in cfg

    with pytest.raises(HTTPException) as exc_info:
        _run(cancel_research("missing-job"))
    assert exc_info.value.status_code == 404

    flag = asyncio.Event()
    jobs["job-test"] = {"done": False, "cancel_event": flag}
    try:
        res_cancel = _run(cancel_research("job-test"))
        assert res_cancel["status"] == "cancelling"
        assert flag.is_set() is True
    finally:
        jobs.pop("job-test", None)

    for fmt in ("pdf", "docx", "md", "html", "txt"):
        req = ExportRequest(
            title="Test Report",
            markdown=SAMPLE_MD,
            format=fmt,
            sources=[ExportSourceItem(**s) for s in SAMPLE_SOURCES],
        )
        res = _run(export_report(req))
        assert res.status_code == 200
        assert len(res.body) > 50

    with pytest.raises(Exception):
        ExportRequest(title="Test", markdown=SAMPLE_MD, format="exe")


def test_agent_helpers(monkeypatch):
    assert extract_domain("https://www.example.com/path") == "example.com"
    assert valid_public_web_url("https://example.com") is True
    assert valid_public_web_url("http://127.0.0.1:8000") is False
    highlights = summarize_analysis_highlights(SAMPLE_MD)
    assert len(highlights) >= 2
    import app.agent as agent_mod
    monkeypatch.setattr(agent_mod, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(agent_mod, "TAVILY_API_KEY", "test-key")
    agent = ResearchAgent()
    try:
        assert agent.gemini._api_client._http_options.api_version == "v1beta"
    finally:
        agent.gemini.close()


def test_agent_cancel_before_plan():
    events = []

    async def capture(ev):
        events.append(ev)

    cancel_flag = asyncio.Event()
    cancel_flag.set()

    agent = ResearchAgent.__new__(ResearchAgent)
    agent.gemini = type("Dummy", (), {"close": lambda self: None})()
    agent.tavily = None
    agent._started_at = None

    _run(agent.run("AI research test topic", "quick", capture, cancel_event=cancel_flag))
    assert any(e["event"] == "cancelled" for e in events)


def test_db_helpers_and_history_endpoints(monkeypatch):
    assert normalize_database_url("postgres://u:p@ep-abc.neon.tech/neondb") == (
        "postgresql://u:p@ep-abc.neon.tech/neondb?sslmode=require"
    )
    assert normalize_database_url("postgresql://u:p@localhost:5432/db") == (
        "postgresql://u:p@localhost:5432/db"
    )
    assert normalize_client_id("  abc-123_xyz!!  ") == "abc-123_xyz"
    assert normalize_client_id("   ") == "default"

    import app.db as db_mod
    monkeypatch.setattr(db_mod, "is_db_configured", lambda: False)
    res_local = _run(get_history(limit=20, offset=0, x_client_id="user1"))
    assert res_local["storage"] == "local"
    assert res_local["items"] == []
    assert res_local["has_more"] is False

    async def fake_list_sessions(client_id, limit=20, offset=0):
        return {
            "storage": "neon",
            "items": [{"id": f"id-{i}", "topic": f"Topic {i}"} for i in range(offset, offset + limit)],
            "has_more": offset + limit < 35,
            "limit": limit,
            "offset": offset,
        }

    async def fake_get_session(session_id, client_id=None):
        return {"id": session_id, "topic": "Mocked Topic", "report": "# Hi"}

    async def fake_clear_sessions(client_id):
        return 3

    import app.main as main_mod
    monkeypatch.setattr(main_mod, "list_sessions", fake_list_sessions)
    monkeypatch.setattr(main_mod, "get_session", fake_get_session)
    monkeypatch.setattr(main_mod, "clear_sessions", fake_clear_sessions)

    page1 = _run(get_history(limit=20, offset=0, x_client_id="user1"))
    assert len(page1["items"]) == 20
    assert page1["has_more"] is True

    page2 = _run(get_history(limit=10, offset=20, x_client_id="user1"))
    assert len(page2["items"]) == 10
    assert page2["has_more"] is True

    detail = _run(get_history_item("5260c990-abd3-4a3b-aafd-39e9cc5303ea", x_client_id="user1"))
    assert detail["topic"] == "Mocked Topic"

    cleared = _run(delete_history(x_client_id="user1"))
    assert cleared == {"deleted": 3}
