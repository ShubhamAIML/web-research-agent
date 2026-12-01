import asyncio
import json
import re
import time
from datetime import datetime, timezone
from uuid import uuid4
from urllib.parse import urlparse

from google import genai
from google.genai import types
from tavily import TavilyClient

from app.config import (
    GEMINI_API_KEY, TAVILY_API_KEY, GEMINI_MODEL, GEMINI_API_VERSION,
    MAX_SEARCHES, MAX_SOURCES, MAX_RESEARCH_ITERATIONS, MAX_CONTENT_LENGTH, REQUEST_TIMEOUT
)


def extract_domain(url: str) -> str:
    try:
        host = urlparse(url).hostname or ""
        return host.removeprefix("www.")
    except ValueError:
        return ""


def summarize_analysis_highlights(analysis_text: str, limit: int = 4) -> list[str]:
    """Extract concise non-empty highlights from the intermediate analysis."""
    highlights: list[str] = []
    for raw_line in (analysis_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            cleaned = line.lstrip("#").strip()
            if cleaned and len(cleaned) <= 140:
                highlights.append(cleaned)
        elif re.match(r"^[-*]\s+", line):
            cleaned = re.sub(r"^[-*]\s+", "", line).strip()
            cleaned = re.sub(r"\*\*(.*?)\*\*", r"\1", cleaned)
            if cleaned:
                highlights.append(cleaned[:180])
        if len(highlights) >= limit:
            break
    return highlights

def valid_public_web_url(url: str) -> bool:
    """Basic URL hygiene. Tavily performs extraction; reject non-web and local targets."""
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        if parsed.scheme not in {"http", "https"}:
            return False
        if not host or host in {"localhost"} or host.endswith((".localhost", ".local")):
            return False
        if host.startswith(("127.", "10.", "192.168.")):
            return False
        if host == "169.254.169.254":
            return False
        if host.startswith("172."):
            second = int(host.split(".")[1])
            if 16 <= second <= 31:
                return False
        return True
    except (ValueError, AttributeError):
        return False

class ResearchAgent:
    def __init__(self):
        self.gemini = genai.Client(
            api_key=GEMINI_API_KEY,
            http_options=types.HttpOptions(api_version=GEMINI_API_VERSION),
        )
        self.tavily = TavilyClient(api_key=TAVILY_API_KEY)
        self._started_at: float | None = None

    async def emit(self, callback, event, message, data=None):
        elapsed = round(time.monotonic() - self._started_at, 1) if self._started_at else 0.0
        await callback({
            "event": event,
            "message": message,
            "data": data or {},
            "elapsed_seconds": elapsed,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

    def generate(self, prompt, json_mode=False):
        config = types.GenerateContentConfig(
            temperature=0.2,
            response_mime_type="application/json" if json_mode else "text/plain",
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        response = self.gemini.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=config
        )
        if not response.text:
            raise RuntimeError("Gemini returned an empty response")
        return response.text.strip()

    async def generate_with_thoughts(
        self,
        prompt,
        callback,
        stage_label,
        json_mode=False,
        answer_delta_event=None,
        cancel_event=None,
    ):
        """Stream Gemini thought summaries (and optional answer deltas) with safe fallback."""
        loop = asyncio.get_running_loop()

        def _emit_delta_sync(event_name: str, payload: dict) -> None:
            elapsed = round(time.monotonic() - self._started_at, 1) if self._started_at else 0.0
            try:
                fut = asyncio.run_coroutine_threadsafe(
                    callback({
                        "event": event_name,
                        "message": stage_label,
                        "data": payload,
                        "elapsed_seconds": elapsed,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }),
                    loop,
                )
                fut.result(timeout=5)
            except Exception:
                pass

        def _run_stream(use_thinking: bool):
            kwargs = {
                "temperature": 0.2,
                "response_mime_type": "application/json" if json_mode else "text/plain",
                "automatic_function_calling": types.AutomaticFunctionCallingConfig(disable=True),
            }
            if use_thinking:
                kwargs["thinking_config"] = types.ThinkingConfig(include_thoughts=True)
            config = types.GenerateContentConfig(**kwargs)
            answer_parts: list[str] = []
            thought_buffer: list[str] = []
            answer_buffer: list[str] = []
            stream = self.gemini.models.generate_content_stream(
                model=GEMINI_MODEL,
                contents=prompt,
                config=config,
            )
            for chunk in stream:
                if cancel_event and cancel_event.is_set():
                    raise asyncio.CancelledError()
                candidates = getattr(chunk, "candidates", None) or []
                if not candidates or not candidates[0].content:
                    continue
                for part in candidates[0].content.parts or []:
                    text = getattr(part, "text", None) or ""
                    if not text:
                        continue
                    if getattr(part, "thought", False):
                        thought_buffer.append(text)
                        combined = "".join(thought_buffer)
                        if len(combined) >= 80 or "\n" in text:
                            thought_buffer.clear()
                            _emit_delta_sync("thought_delta", {"thought": combined, "stage": stage_label})
                    else:
                        answer_parts.append(text)
                        if answer_delta_event:
                            answer_buffer.append(text)
                            combined_ans = "".join(answer_buffer)
                            if len(combined_ans) >= 48 or "\n" in text:
                                answer_buffer.clear()
                                _emit_delta_sync(answer_delta_event, {"delta": combined_ans})
            if thought_buffer:
                _emit_delta_sync("thought_delta", {"thought": "".join(thought_buffer), "stage": stage_label})
            if answer_delta_event and answer_buffer:
                _emit_delta_sync(answer_delta_event, {"delta": "".join(answer_buffer)})
            result_text = "".join(answer_parts).strip()
            if not result_text:
                raise RuntimeError("Gemini returned an empty response")
            return result_text

        try:
            return await self.call_with_timeout(_run_stream, True)
        except (asyncio.TimeoutError, asyncio.CancelledError):
            raise
        except Exception:
            if answer_delta_event:
                try:
                    return await self.call_with_timeout(_run_stream, False)
                except (asyncio.TimeoutError, asyncio.CancelledError):
                    raise
                except Exception:
                    pass
            return await self.call_with_timeout(self.generate, prompt, json_mode)

    async def call_with_timeout(self, func, *args, **kwargs):
        return await asyncio.wait_for(
            asyncio.to_thread(func, *args, **kwargs),
            timeout=REQUEST_TIMEOUT
        )

    async def create_plan(self, topic, callback, cancel_event=None):
        if cancel_event and cancel_event.is_set():
            raise asyncio.CancelledError()
        await self.emit(
            callback,
            "thinking",
            "Breaking down the research question and identifying key angles",
            {"phase": "understand", "topic": topic}
        )
        prompt = f"""
You are a research planner. Create a concise research plan for this objective:
{topic}

Return JSON only, with this exact shape:
{{
  "objective": "short objective",
  "research_questions": ["question 1", "question 2"],
  "search_queries": ["specific search query 1", "specific search query 2"]
}}
Generate 4 to 8 research questions and 4 to 8 distinct, focused search queries.
Do not answer the questions. Do not include markdown fences.
"""
        raw = await self.generate_with_thoughts(
            prompt,
            callback,
            "Planning research questions and search queries",
            json_mode=True,
            cancel_event=cancel_event,
        )
        cleaned_raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
        try:
            plan = json.loads(cleaned_raw)
        except json.JSONDecodeError as exc:
            raise RuntimeError("Planner returned invalid JSON") from exc

        questions = plan.get("research_questions")
        queries = plan.get("search_queries")
        if not isinstance(questions, list) or not questions:
            raise RuntimeError("Planner did not provide research questions")
        if not isinstance(queries, list) or not queries:
            raise RuntimeError("Planner did not provide search queries")

        return {
            "objective": str(plan.get("objective") or topic)[:1000],
            "research_questions": [str(x)[:500] for x in questions[:8]],
            "search_queries": [str(x)[:500] for x in queries[:8]]
        }

    async def search(self, query, time_range=None, include_domains=None, exclude_domains=None):
        kwargs = {
            "query": query,
            "search_depth": "advanced",
            "max_results": 5,
            "include_answer": False,
        }
        if time_range:
            kwargs["time_range"] = time_range
        if include_domains:
            kwargs["include_domains"] = include_domains
        if exclude_domains:
            kwargs["exclude_domains"] = exclude_domains
        return await self.call_with_timeout(self.tavily.search, **kwargs)

    async def extract(self, urls):
        if not urls:
            return {"results": []}
        return await self.call_with_timeout(self.tavily.extract, urls=urls)

    async def identify_gaps(
        self,
        topic,
        plan,
        sources,
        executed_queries,
        max_followup,
        callback,
        cancel_event=None,
    ):
        if cancel_event and cancel_event.is_set():
            raise asyncio.CancelledError()
        if max_followup <= 0 or not sources:
            return []

        await self.emit(
            callback,
            "thinking",
            "Evaluating evidence coverage for gaps",
            {"phase": "search", "source_count": len(sources)}
        )
        source_digest = "\n".join(
            f"- {s['title']} ({extract_domain(s['url'])}): {s['content'][:260]}"
            for s in sources[:12]
        )
        prompt = f"""
You are a research quality reviewer.
Objective: {topic}
Research questions: {json.dumps(plan['research_questions'], ensure_ascii=False)}
Already executed queries: {json.dumps(executed_queries, ensure_ascii=False)}

Collected evidence summaries:
{source_digest}

Are there major unanswered research questions or missing recent/concrete data?
Return JSON only with shape:
{{"gaps_found": true/false, "followup_queries": ["query 1", "query 2"]}}
Provide at most {max_followup} focused, non-duplicate search queries. If coverage is solid, return gaps_found: false and an empty list.
"""
        try:
            raw = await self.generate_with_thoughts(
                prompt,
                callback,
                "Checking for evidence gaps",
                json_mode=True,
                cancel_event=cancel_event,
            )
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
            data = json.loads(cleaned)
            queries = data.get("followup_queries") or []
            seen_q = {q.lower().strip() for q in executed_queries}
            valid = []
            for q in queries:
                q_str = str(q).strip()[:500]
                if q_str and q_str.lower() not in seen_q:
                    seen_q.add(q_str.lower())
                    valid.append(q_str)
                if len(valid) >= max_followup:
                    break
            return valid
        except (asyncio.CancelledError, asyncio.TimeoutError):
            raise
        except Exception:
            return []

    async def analyze(self, topic, plan, sources, callback, cancel_event=None):
        if cancel_event and cancel_event.is_set():
            raise asyncio.CancelledError()
        await self.emit(
            callback,
            "analyzing",
            f"Cross-referencing {len(sources)} sources against {len(plan['research_questions'])} research questions",
            {
                "phase": "analyze",
                "source_count": len(sources),
                "question_count": len(plan["research_questions"]),
            }
        )
        source_blocks = []
        for index, source in enumerate(sources, start=1):
            source_blocks.append(
                f"SOURCE [{index}]\nTITLE: {source['title']}\n"
                f"URL: {source['url']}\nCONTENT:\n{source['content'][:6500]}"
            )
        prompt = f"""
You are a careful research analyst.
Research objective: {topic}
Research questions: {json.dumps(plan['research_questions'], ensure_ascii=False)}

Evidence:
{chr(10).join(source_blocks)}

Analyze only the supplied evidence. Do not invent facts, dates, figures or citations.
Use numeric citations [1], [2] when making factual claims. Distinguish sourced facts
from your analysis. Mention contradictions and evidence gaps. If evidence is weak,
say so. Produce a detailed structured analysis.
"""
        analysis = await self.generate_with_thoughts(
            prompt,
            callback,
            "Analyzing collected evidence",
            json_mode=False,
            cancel_event=cancel_event,
        )
        highlights = summarize_analysis_highlights(analysis)
        await self.emit(
            callback,
            "analysis_complete",
            "Synthesized key themes and verified evidence gaps",
            {"phase": "analyze", "summary_points": highlights}
        )
        return analysis

    async def write_report(self, topic, analysis, sources, callback, cancel_event=None):
        if cancel_event and cancel_event.is_set():
            raise asyncio.CancelledError()
        await self.emit(
            callback,
            "reporting",
            f"Drafting structured report with {len(sources)} citations",
            {"phase": "report", "source_count": len(sources)}
        )
        source_list = "\n".join(
            f"[{i}] {s['title']} — {s['url']}"
            for i, s in enumerate(sources, start=1)
        )
        prompt = f"""
Write a professional Markdown research report for:
{topic}

Analysis:
{analysis}

Available sources:
{source_list}

Include:
# Executive Summary
# Introduction and Scope
# Key Findings
# Detailed Analysis
# Opportunities
# Risks and Limitations
# Conclusion
# Sources

Use subtle numeric citations like [1] or [1, 2] for claims. Only use supplied evidence.
Do not fabricate facts, source details or statistics. State limitations clearly.

Visuals policy (use ONLY when genuinely helpful—never add visuals unnecessarily):
- Include at most ONE concise ```mermaid diagram (flowchart TD, flowchart LR, sequenceDiagram, timeline, stateDiagram-v2, classDiagram, or erDiagram) ONLY when a multi-step workflow, architecture, timeline, or entity relationship is much clearer visually; always use quoted node labels like A["Label"].
- Include at most ONE concise ```chart JSON block ONLY when sources contain verified quantitative comparisons or time-series numbers across 3+ items/periods:
  ```chart
  {{"type":"bar","title":"Chart Title","labels":["Item A","Item B","Item C"],"datasets":[{{"label":"Metric (Unit)","data":[42,68,55]}}]}}
  ```
  Supported types: "bar", "line", "pie", "doughnut", "radar". Never invent, estimate, or round unverified numbers in charts or diagrams.
"""
        return await self.generate_with_thoughts(
            prompt,
            callback,
            "Structuring and writing the report",
            json_mode=False,
            answer_delta_event="report_delta",
            cancel_event=cancel_event,
        )

    async def _execute_search_wave(
        self,
        queries,
        sources,
        seen_urls,
        callback,
        cancel_event,
        search_filters,
        start_index=1,
        total_queries=None,
    ):
        """Run a batch of search queries concurrently, deduplicate URLs, and extract pages."""
        if not queries or len(sources) >= MAX_SOURCES:
            return 0

        total = total_queries or (start_index + len(queries) - 1)
        sem = asyncio.Semaphore(3)

        async def _search_one(idx, query):
            if cancel_event and cancel_event.is_set():
                raise asyncio.CancelledError()
            async with sem:
                if cancel_event and cancel_event.is_set():
                    raise asyncio.CancelledError()
                await self.emit(
                    callback,
                    "searching",
                    f"Searching the web ({idx}/{total})",
                    {
                        "phase": "search",
                        "query": query,
                        "query_index": idx,
                        "total_queries": total,
                    }
                )
                result = await self.search(
                    query,
                    time_range=search_filters.get("time_range"),
                    include_domains=search_filters.get("include_domains"),
                    exclude_domains=search_filters.get("exclude_domains"),
                )
                return query, result

        search_outputs = await asyncio.gather(
            *[_search_one(start_index + offset, q) for offset, q in enumerate(queries)]
        )

        all_candidates = []
        for query, result in search_outputs:
            if len(sources) + len(all_candidates) >= MAX_SOURCES:
                break
            query_candidates = []
            for item in result.get("results", []):
                if len(sources) + len(all_candidates) + len(query_candidates) >= MAX_SOURCES:
                    break
                url = item.get("url", "")
                if url and valid_public_web_url(url) and url not in seen_urls:
                    seen_urls.add(url)
                    query_candidates.append((query, item))

            found_preview = [
                {
                    "title": str(item.get("title") or "Untitled")[:140],
                    "url": item["url"],
                    "domain": extract_domain(item["url"]),
                    "snippet": str(item.get("content") or "")[:180],
                }
                for _, item in query_candidates
            ]
            await self.emit(
                callback,
                "search_complete",
                f"Found {len(query_candidates)} new relevant results",
                {
                    "phase": "search",
                    "query": query,
                    "result_count": len(query_candidates),
                    "results": found_preview,
                }
            )
            all_candidates.extend(query_candidates)

        if cancel_event and cancel_event.is_set():
            raise asyncio.CancelledError()

        if all_candidates:
            urls = [item["url"] for _, item in all_candidates]
            await self.emit(
                callback,
                "extracting",
                f"Reading {len(urls)} webpages",
                {
                    "phase": "read",
                    "urls": urls,
                    "domains": [extract_domain(u) for u in urls],
                }
            )
            extracted_map = {}
            for chunk_start in range(0, len(urls), 10):
                if cancel_event and cancel_event.is_set():
                    raise asyncio.CancelledError()
                url_batch = urls[chunk_start:chunk_start + 10]
                try:
                    extracted = await self.extract(url_batch)
                    for item in extracted.get("results", []):
                        extracted_map[item.get("url")] = item.get("raw_content", "")
                except Exception:
                    pass

            newly_added = []
            for query, item in all_candidates:
                if len(sources) >= MAX_SOURCES:
                    break
                content = extracted_map.get(item["url"]) or item.get("content", "")
                if not content.strip():
                    continue
                source_entry = {
                    "title": str(item.get("title") or "Untitled")[:300],
                    "url": item["url"],
                    "content": content[:MAX_CONTENT_LENGTH],
                    "query": query,
                    "score": float(item.get("score") or 0)
                }
                sources.append(source_entry)
                newly_added.append({
                    "id": str(len(sources)),
                    "title": source_entry["title"],
                    "url": source_entry["url"],
                    "domain": extract_domain(source_entry["url"]),
                })

            await self.emit(
                callback,
                "source_update",
                f"Collected {len(sources)} usable sources",
                {
                    "phase": "read",
                    "source_count": len(sources),
                    "completed_queries": start_index + len(queries) - 1,
                    "added_sources": newly_added,
                }
            )

        return len(queries)

    async def run(
        self,
        topic,
        depth,
        callback,
        cancel_event=None,
        time_range=None,
        include_domains=None,
        exclude_domains=None,
        client_id="default",
    ):
        sources = []
        seen_urls = set()
        recorded_events = []
        self._started_at = time.monotonic()
        search_filters = {
            "time_range": time_range,
            "include_domains": include_domains or [],
            "exclude_domains": exclude_domains or [],
        }

        async def record_and_emit(payload):
            ev_name = payload.get("event")
            if ev_name == "thought_delta":
                # Coalesce consecutive thought_delta chunks so stored JSONB stays compact.
                if recorded_events and recorded_events[-1].get("event") == "thought_delta":
                    recorded_events[-1]["data"]["thought"] += payload.get("data", {}).get("thought", "")
                else:
                    recorded_events.append({
                        "event": "thought_delta",
                        "message": payload.get("message", ""),
                        "data": dict(payload.get("data") or {}),
                        "elapsed_seconds": payload.get("elapsed_seconds", 0),
                        "timestamp": payload.get("timestamp"),
                    })
            elif ev_name not in {"report_delta", "completed"}:
                recorded_events.append(payload)
            await callback(payload)

        try:
            await self.emit(
                record_and_emit,
                "planning",
                "Formulating research strategy",
                {"phase": "plan", "depth": depth}
            )
            plan = await self.create_plan(topic, record_and_emit, cancel_event=cancel_event)
            await self.emit(record_and_emit, "plan_complete", "Research strategy ready", {
                "phase": "plan",
                "objective": plan["objective"],
                "questions": plan["research_questions"],
                "queries": plan["search_queries"]
            })

            limits = {"quick": 3, "standard": 5, "deep": 8}
            total_budget = min(limits[depth], MAX_SEARCHES)
            adaptive_reserve = 2 if (depth in {"standard", "deep"} and MAX_RESEARCH_ITERATIONS > 1 and total_budget >= 4) else 0
            wave1_limit = max(1, total_budget - adaptive_reserve)
            wave1_queries = plan["search_queries"][:wave1_limit]

            completed_queries = await self._execute_search_wave(
                wave1_queries,
                sources,
                seen_urls,
                record_and_emit,
                cancel_event,
                search_filters,
                start_index=1,
                total_queries=len(wave1_queries),
            )

            # Adaptive follow-up search pass if coverage gaps exist
            remaining_budget = total_budget - completed_queries
            if (
                adaptive_reserve > 0
                and remaining_budget > 0
                and len(sources) < MAX_SOURCES
                and not (cancel_event and cancel_event.is_set())
            ):
                followup_queries = await self.identify_gaps(
                    topic,
                    plan,
                    sources,
                    wave1_queries,
                    min(adaptive_reserve, remaining_budget),
                    record_and_emit,
                    cancel_event=cancel_event,
                )
                if followup_queries:
                    completed_queries += await self._execute_search_wave(
                        followup_queries,
                        sources,
                        seen_urls,
                        record_and_emit,
                        cancel_event,
                        search_filters,
                        start_index=completed_queries + 1,
                        total_queries=completed_queries + len(followup_queries),
                    )

            if not sources:
                raise RuntimeError("No usable sources were found. Try broadening your topic or search filters.")

            analysis = await self.analyze(topic, plan, sources, record_and_emit, cancel_event=cancel_event)
            report = await self.write_report(topic, analysis, sources, record_and_emit, cancel_event=cancel_event)

            report_id = str(uuid4())
            from app.config import REPORT_DIR
            from app.db import save_session
            report_path = REPORT_DIR / f"{report_id}.md"
            report_path.write_text(report, encoding="utf-8")

            duration_seconds = round(time.monotonic() - self._started_at, 1)
            source_payload = [
                {
                    "id": str(i),
                    "title": s["title"],
                    "url": s["url"],
                    "domain": extract_domain(s["url"]),
                    "query": s["query"],
                }
                for i, s in enumerate(sources, start=1)
            ]

            persisted = await save_session({
                "id": report_id,
                "client_id": client_id,
                "topic": topic,
                "depth": depth,
                "duration_seconds": duration_seconds,
                "source_count": len(sources),
                "query_count": completed_queries,
                "plan": {
                    "objective": plan["objective"],
                    "questions": plan["research_questions"],
                    "queries": plan["search_queries"],
                },
                "events": recorded_events,
                "sources": source_payload,
                "report": report,
            })

            await self.emit(callback, "completed", "Research completed successfully", {
                "phase": "done",
                "topic": topic,
                "depth": depth,
                "duration_seconds": duration_seconds,
                "report": report,
                "report_id": report_id,
                "persisted": persisted,
                "source_count": len(sources),
                "completed_queries": completed_queries,
                "sources": source_payload,
            })
        except asyncio.CancelledError:
            await self.emit(
                callback,
                "cancelled",
                "Research stopped by user",
                {"phase": "cancelled"}
            )
        except asyncio.TimeoutError:
            await self.emit(callback, "error", "A research operation timed out",
                            {"error": "An external API request exceeded the configured timeout."})
        except Exception as exc:
            await self.emit(callback, "error", "Research could not be completed",
                            {"error": str(exc)[:1000]})
        finally:
            try:
                self.gemini.close()
            except Exception:
                pass
