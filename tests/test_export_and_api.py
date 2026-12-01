import asyncio
import io
import zipfile
import pytest
from fastapi import HTTPException

from app.agent import ResearchAgent, extract_domain, summarize_analysis_highlights, valid_public_web_url
from app.config import MAX_HISTORY_ITEMS
from app.db import (
    _parse_created_at,
    _session_uuid_or_deterministic,
    merge_sessions,
    normalize_client_id,
    normalize_database_url,
)
from app.export import parse_markdown_blocks, render_export
from app.main import (
    cancel_research,
    config_check,
    delete_history,
    delete_history_item,
    export_report,
    get_history,
    get_history_item,
    get_public_report,
    health,
    home,
    jobs,
    merge_history,
    research_limiter,
    shared_report_page,
)
from app.models import ExportRequest, ExportSourceItem, LocalHistorySession, MergeHistoryRequest
from app.rate_limit import SlidingWindowRateLimiter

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
    assert "siteFooter" in html_text
    assert "Shubham Kumar" in html_text
    assert "shuffleSuggestionsBtn" in html_text
    assert "historySearchInput" in html_text
    assert "syncKeyBtn" in html_text
    assert "shareReportBtn" in html_text
    assert "reportToc" not in html_text
    assert "confirmDeleteModal" in html_text
    assert "mergeSyncHistoryCheckbox" in html_text
    assert "syncInfoBtn" in html_text
    assert "syncInfoModal" in html_text
    assert "copyPromptBtn" in html_text
    assert "logo.svg" in html_text
    assert "mermaid" in html_text
    assert "chart.js" in html_text
    assert "Gemini AI" not in html_text
    assert "threadBottomBar" not in html_text
    assert "sourceStripWrap" not in html_text
    assert 'data-depth="quick"' in html_text
    assert 'data-depth="deep"' in html_text

    assert _run(health()) == {"status": "healthy"}
    cfg = _run(config_check())
    assert cfg["model"] == "gemini-flash-lite-latest"
    assert cfg["max_history"] == MAX_HISTORY_ITEMS == 100
    assert cfg["rate_limit"]["max_requests"] == 5
    assert "database" in cfg
    assert "configured" in cfg

    shared_html = _run(shared_report_page("5260c990-abd3-4a3b-aafd-39e9cc5303ea"))
    assert shared_html.path.name == "index.html"
    with pytest.raises(HTTPException) as bad_share:
        _run(shared_report_page("not-a-uuid"))
    assert bad_share.value.status_code == 400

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


def test_write_report_prompt_formats_cleanly():
    events = []
    captured = {}

    async def capture(ev):
        events.append(ev)

    async def fake_generate(prompt, callback, stage_label, json_mode=False, answer_delta_event=None, cancel_event=None):
        captured["prompt"] = prompt
        return "# Report\n\nDone [1]."

    agent = ResearchAgent.__new__(ResearchAgent)
    agent._started_at = None
    agent.generate_with_thoughts = fake_generate

    result = _run(
        agent.write_report(
            "Poultry market in Bihar",
            "Verified analysis summary",
            [{"title": "Source One", "url": "https://example.com/1"}],
            capture,
        )
    )
    assert result.startswith("# Report")
    assert '"type":"bar"' in captured["prompt"]
    assert any(e["event"] == "reporting" for e in events)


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

    async def fake_list_sessions(client_id, limit=20, offset=0, query=None):
        all_items = [{"id": f"id-{i}", "topic": f"Topic {i}"} for i in range(35)]
        if query:
            all_items = [x for x in all_items if query.lower() in x["topic"].lower()]
        sliced = all_items[offset:offset + limit]
        return {
            "storage": "neon",
            "items": sliced,
            "has_more": offset + limit < len(all_items),
            "limit": limit,
            "offset": offset,
        }

    async def fake_get_session(session_id, client_id=None):
        return {"id": session_id, "topic": "Mocked Topic", "report": "# Hi", "sources": []}

    async def fake_clear_sessions(client_id):
        return 3

    async def fake_delete_session(session_id, client_id):
        return session_id == "5260c990-abd3-4a3b-aafd-39e9cc5303ea"

    import app.main as main_mod
    monkeypatch.setattr(main_mod, "list_sessions", fake_list_sessions)
    monkeypatch.setattr(main_mod, "get_session", fake_get_session)
    monkeypatch.setattr(main_mod, "clear_sessions", fake_clear_sessions)
    monkeypatch.setattr(main_mod, "delete_session", fake_delete_session)

    page1 = _run(get_history(limit=20, offset=0, q=None, x_client_id="user1"))
    assert len(page1["items"]) == 20
    assert page1["has_more"] is True

    page2 = _run(get_history(limit=10, offset=20, q=None, x_client_id="user1"))
    assert len(page2["items"]) == 10
    assert page2["has_more"] is True

    filtered = _run(get_history(limit=20, offset=0, q="Topic 10", x_client_id="user1"))
    assert len(filtered["items"]) == 1
    assert filtered["items"][0]["topic"] == "Topic 10"

    detail = _run(get_history_item("5260c990-abd3-4a3b-aafd-39e9cc5303ea", x_client_id="user1"))
    assert detail["topic"] == "Mocked Topic"

    public_doc = _run(get_public_report("5260c990-abd3-4a3b-aafd-39e9cc5303ea"))
    assert public_doc["topic"] == "Mocked Topic"

    deleted_one = _run(delete_history_item("5260c990-abd3-4a3b-aafd-39e9cc5303ea", x_client_id="user1"))
    assert deleted_one["deleted"] is True

    with pytest.raises(HTTPException) as missing_del:
        _run(delete_history_item("00000000-0000-0000-0000-000000000000", x_client_id="user1"))
    assert missing_del.value.status_code == 404

    cleared = _run(delete_history(x_client_id="user1"))
    assert cleared == {"deleted": 3}


def test_rate_limiter_limit_five():
    limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=3600)
    for idx in range(5):
        allowed, remaining, retry = limiter.check_and_record("1.2.3.4")
        assert allowed is True
        assert remaining == 4 - idx
        assert retry == 0
    allowed, remaining, retry = limiter.check_and_record("1.2.3.4")
    assert allowed is False
    assert remaining == 0
    assert retry > 0
    # Different IP still allowed
    other_ok, other_rem, _ = limiter.check_and_record("5.6.7.8")
    assert other_ok is True
    assert other_rem == 4
    assert research_limiter.max_requests == 5


def test_merge_history_union_and_same_topic_preservation(monkeypatch):
    import app.db as db_mod
    import app.main as main_mod

    # Non-UUID legacy IDs map deterministically, valid UUIDs pass through unchanged
    valid_uid = "5260c990-abd3-4a3b-aafd-39e9cc5303ea"
    assert _session_uuid_or_deterministic(valid_uid, "dev-b") == valid_uid
    det_a = _session_uuid_or_deterministic("local-123", "dev-b")
    det_b = _session_uuid_or_deterministic("local-123", "dev-b")
    assert det_a == det_b
    assert _parse_created_at("2026-12-01T20:00:00Z") is not None
    assert _parse_created_at("not-a-date") is None

    # Offline / no-DB mode reports local storage without failing
    monkeypatch.setattr(db_mod, "is_db_configured", lambda: False)
    local_res = _run(
        merge_sessions(
            source_client_id="device-b",
            target_client_id="device-a",
            local_sessions=[{"id": valid_uid, "topic": "AI Agents", "report": "# One"}],
        )
    )
    assert local_res["storage"] == "local"
    assert local_res["total_count"] == 1

    # Mocked Neon union: keep same-topic sessions separate by unique ID
    in_memory_rows = [
        {"id": "11111111-1111-1111-1111-111111111111", "client_id": "device-a", "topic": "AI Agents", "report": "# Device A Report"},
        {"id": "22222222-2222-2222-2222-222222222222", "client_id": "device-b", "topic": "AI Agents", "report": "# Device B Report"},
        {"id": "33333333-3333-3333-3333-333333333333", "client_id": "device-b", "topic": "Quantum Chips", "report": "# Quantum Report"},
    ]

    async def fake_merge_sessions(source_client_id, target_client_id, local_sessions=None):
        moved = 0
        for row in in_memory_rows:
            if row["client_id"] == source_client_id:
                row["client_id"] = target_client_id
                moved += 1
        existing_ids = {row["id"] for row in in_memory_rows}
        added_local = 0
        for item in local_sessions or []:
            if item["id"] not in existing_ids and item.get("report"):
                in_memory_rows.append({
                    "id": item["id"],
                    "client_id": target_client_id,
                    "topic": item["topic"],
                    "report": item["report"],
                })
                existing_ids.add(item["id"])
                added_local += 1
        merged_rows = [r for r in in_memory_rows if r["client_id"] == target_client_id]
        return {
            "storage": "neon",
            "merged_from_source": moved,
            "merged_from_local": added_local,
            "total_count": len(merged_rows),
        }

    monkeypatch.setattr(main_mod, "merge_sessions", fake_merge_sessions)
    req = MergeHistoryRequest(
        source_client_id="device-b",
        local_sessions=[
            LocalHistorySession(
                id="44444444-4444-4444-4444-444444444444",
                topic="AI Agents",
                report="# Offline Device B Same Topic Report",
            )
        ],
    )
    res = _run(merge_history(req, x_client_id="device-a"))
    assert res["storage"] == "neon"
    assert res["merged_from_source"] == 2
    assert res["merged_from_local"] == 1
    assert res["total_count"] == 4
    # Same topic "AI Agents" appears 3 times cleanly with distinct IDs & reports
    ai_agent_rows = [r for r in in_memory_rows if r["client_id"] == "device-a" and r["topic"] == "AI Agents"]
    assert len(ai_agent_rows) == 3
