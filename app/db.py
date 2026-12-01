import asyncio
import json
import logging
import re
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from app.config import DATABASE_URL, MAX_HISTORY_ITEMS

logger = logging.getLogger(__name__)

_SCHEMA_READY = False
_INIT_LOCK = asyncio.Lock()

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS research_history (
    id UUID PRIMARY KEY,
    client_id TEXT NOT NULL DEFAULT 'default',
    topic TEXT NOT NULL,
    depth TEXT NOT NULL,
    duration_seconds DOUBLE PRECISION NOT NULL DEFAULT 0,
    source_count INTEGER NOT NULL DEFAULT 0,
    query_count INTEGER NOT NULL DEFAULT 0,
    plan_json JSONB,
    events_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    sources_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    report_markdown TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""

CREATE_INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_research_history_client_created
ON research_history (client_id, created_at DESC);
"""


def normalize_client_id(raw: str | None) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "", (raw or "").strip())
    return cleaned[:64] or "default"


def normalize_database_url(url: str) -> str:
    """Normalize postgres:// URLs and ensure sslmode=require for Neon/cloud hosts."""
    trimmed = (url or "").strip()
    if not trimmed:
        return ""
    if trimmed.startswith("postgres://"):
        trimmed = "postgresql://" + trimmed[len("postgres://"):]
    parsed = urlparse(trimmed)
    host = (parsed.hostname or "").lower()
    query_params = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if host not in {"localhost", "127.0.0.1", "::1"} and "sslmode" not in query_params:
        query_params["sslmode"] = "require"
    new_query = urlencode(query_params)
    return urlunparse(parsed._replace(query=new_query))


def is_db_configured() -> bool:
    return bool(DATABASE_URL)


def _connect():
    import psycopg

    dsn = normalize_database_url(DATABASE_URL)
    return psycopg.connect(dsn, connect_timeout=10)


def _ensure_schema_sync() -> None:
    global _SCHEMA_READY
    if _SCHEMA_READY or not is_db_configured():
        return
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(CREATE_TABLE_SQL)
            cur.execute(CREATE_INDEX_SQL)
        conn.commit()
    _SCHEMA_READY = True


async def init_db() -> bool:
    """Initialize Neon schema safely on startup. Returns True if ready."""
    if not is_db_configured():
        return False
    async with _INIT_LOCK:
        if _SCHEMA_READY:
            return True
        try:
            await asyncio.to_thread(_ensure_schema_sync)
            return True
        except Exception as exc:
            logger.warning("Neon DB initialization skipped/failed: %s", exc)
            return False


def _save_session_sync(record: dict[str, Any], max_items: int) -> None:
    _ensure_schema_sync()
    client_id = normalize_client_id(record.get("client_id"))
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO research_history (
                    id, client_id, topic, depth, duration_seconds,
                    source_count, query_count, plan_json, events_json,
                    sources_json, report_markdown
                )
                VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s)
                ON CONFLICT (id) DO UPDATE SET
                    topic = EXCLUDED.topic,
                    depth = EXCLUDED.depth,
                    duration_seconds = EXCLUDED.duration_seconds,
                    source_count = EXCLUDED.source_count,
                    query_count = EXCLUDED.query_count,
                    plan_json = EXCLUDED.plan_json,
                    events_json = EXCLUDED.events_json,
                    sources_json = EXCLUDED.sources_json,
                    report_markdown = EXCLUDED.report_markdown
                """,
                (
                    str(record["id"]),
                    client_id,
                    str(record["topic"])[:1000],
                    str(record["depth"])[:32],
                    float(record.get("duration_seconds") or 0),
                    int(record.get("source_count") or 0),
                    int(record.get("query_count") or 0),
                    json.dumps(record.get("plan"), ensure_ascii=False) if record.get("plan") is not None else None,
                    json.dumps(record.get("events") or [], ensure_ascii=False),
                    json.dumps(record.get("sources") or [], ensure_ascii=False),
                    str(record.get("report") or ""),
                ),
            )
            cur.execute(
                """
                DELETE FROM research_history
                WHERE client_id = %s
                  AND id NOT IN (
                      SELECT id FROM research_history
                      WHERE client_id = %s
                      ORDER BY created_at DESC
                      LIMIT %s
                  )
                """,
                (client_id, client_id, max(1, max_items)),
            )
        conn.commit()


async def save_session(record: dict[str, Any]) -> bool:
    if not is_db_configured():
        return False
    try:
        await asyncio.to_thread(_save_session_sync, record, MAX_HISTORY_ITEMS)
        return True
    except Exception as exc:
        logger.warning("Failed to persist session to Neon DB: %s", exc)
        return False


def _list_sessions_sync(
    client_id: str, limit: int, offset: int, query: str | None = None
) -> dict[str, Any]:
    _ensure_schema_sync()
    cid = normalize_client_id(client_id)
    cleaned_query = (query or "").strip()
    with _connect() as conn:
        with conn.cursor() as cur:
            if cleaned_query:
                pattern = f"%{cleaned_query}%"
                cur.execute(
                    """
                    SELECT id::text, topic, depth, duration_seconds, source_count, query_count, created_at
                    FROM research_history
                    WHERE client_id = %s AND topic ILIKE %s
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                    """,
                    (cid, pattern, limit + 1, offset),
                )
            else:
                cur.execute(
                    """
                    SELECT id::text, topic, depth, duration_seconds, source_count, query_count, created_at
                    FROM research_history
                    WHERE client_id = %s
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                    """,
                    (cid, limit + 1, offset),
                )
            rows = cur.fetchall()

    has_more = len(rows) > limit
    items = []
    for row in rows[:limit]:
        items.append({
            "id": row[0],
            "topic": row[1],
            "depth": row[2],
            "durationSeconds": float(row[3] or 0),
            "sourceCount": int(row[4] or 0),
            "queryCount": int(row[5] or 0),
            "createdAt": row[6].isoformat() if row[6] else None,
        })
    return {
        "storage": "neon",
        "items": items,
        "has_more": has_more,
        "limit": limit,
        "offset": offset,
    }


async def list_sessions(
    client_id: str, limit: int = 20, offset: int = 0, query: str | None = None
) -> dict[str, Any]:
    if not is_db_configured():
        return {
            "storage": "local",
            "items": [],
            "has_more": False,
            "limit": limit,
            "offset": offset,
        }
    return await asyncio.to_thread(_list_sessions_sync, client_id, limit, offset, query)


def _get_session_sync(session_id: str, client_id: str | None) -> dict[str, Any] | None:
    _ensure_schema_sync()
    with _connect() as conn:
        with conn.cursor() as cur:
            if client_id:
                cur.execute(
                    """
                    SELECT id::text, topic, depth, duration_seconds, source_count, query_count,
                           plan_json, events_json, sources_json, report_markdown, created_at
                    FROM research_history
                    WHERE id = %s::uuid AND client_id = %s
                    """,
                    (session_id, normalize_client_id(client_id)),
                )
            else:
                cur.execute(
                    """
                    SELECT id::text, topic, depth, duration_seconds, source_count, query_count,
                           plan_json, events_json, sources_json, report_markdown, created_at
                    FROM research_history
                    WHERE id = %s::uuid
                    """,
                    (session_id,),
                )
            row = cur.fetchone()
    if not row:
        return None
    return {
        "id": row[0],
        "reportId": row[0],
        "topic": row[1],
        "depth": row[2],
        "durationSeconds": float(row[3] or 0),
        "sourceCount": int(row[4] or 0),
        "queryCount": int(row[5] or 0),
        "plan": row[6],
        "events": row[7] or [],
        "sources": row[8] or [],
        "report": row[9] or "",
        "createdAt": row[10].isoformat() if row[10] else None,
    }


async def get_session(session_id: str, client_id: str | None = None) -> dict[str, Any] | None:
    if not is_db_configured():
        return None
    return await asyncio.to_thread(_get_session_sync, session_id, client_id)


def _clear_sessions_sync(client_id: str) -> int:
    _ensure_schema_sync()
    cid = normalize_client_id(client_id)
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM research_history WHERE client_id = %s", (cid,))
            deleted = cur.rowcount or 0
        conn.commit()
    return deleted


async def clear_sessions(client_id: str) -> int:
    if not is_db_configured():
        return 0
    return await asyncio.to_thread(_clear_sessions_sync, client_id)


def _delete_session_sync(session_id: str, client_id: str) -> bool:
    _ensure_schema_sync()
    cid = normalize_client_id(client_id)
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM research_history WHERE id = %s::uuid AND client_id = %s",
                (session_id, cid),
            )
            deleted = (cur.rowcount or 0) > 0
        conn.commit()
    return deleted


async def delete_session(session_id: str, client_id: str) -> bool:
    if not is_db_configured():
        return False
    return await asyncio.to_thread(_delete_session_sync, session_id, client_id)
