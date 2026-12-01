from typing import Optional
from pydantic import BaseModel, Field, field_validator


def _clean_domain_list(values: list[str] | str | None) -> list[str]:
    if not values:
        return []
    raw_items = values.split(",") if isinstance(values, str) else values
    cleaned: list[str] = []
    for item in raw_items:
        dom = str(item).strip().lower()
        dom = dom.removeprefix("https://").removeprefix("http://").split("/")[0]
        if dom and "." in dom and len(dom) <= 253 and dom not in cleaned:
            cleaned.append(dom)
        if len(cleaned) >= 10:
            break
    return cleaned


class ResearchRequest(BaseModel):
    topic: str = Field(min_length=5, max_length=1000)
    depth: str = "standard"
    time_range: Optional[str] = None
    include_domains: list[str] = Field(default_factory=list)
    exclude_domains: list[str] = Field(default_factory=list)

    @field_validator("topic")
    @classmethod
    def topic_not_blank(cls, value):
        if not value.strip():
            raise ValueError("Research topic cannot be blank")
        return value.strip()

    @field_validator("depth")
    @classmethod
    def valid_depth(cls, value):
        if value not in {"quick", "standard", "deep"}:
            raise ValueError("Depth must be quick, standard, or deep")
        return value

    @field_validator("time_range")
    @classmethod
    def valid_time_range(cls, value):
        if value is None:
            return None
        cleaned = value.strip().lower()
        if not cleaned or cleaned == "any":
            return None
        if cleaned not in {"day", "week", "month", "year"}:
            raise ValueError("time_range must be day, week, month, or year")
        return cleaned

    @field_validator("include_domains", "exclude_domains", mode="before")
    @classmethod
    def valid_domains(cls, value):
        return _clean_domain_list(value)


class ExportSourceItem(BaseModel):
    id: str = "S1"
    title: str = "Untitled"
    url: str = ""
    query: Optional[str] = None


class ExportRequest(BaseModel):
    title: str = Field(default="Research Report", max_length=300)
    markdown: str = Field(min_length=1, max_length=500000)
    format: str = "pdf"
    sources: list[ExportSourceItem] = Field(default_factory=list)

    @field_validator("format")
    @classmethod
    def valid_format(cls, value):
        cleaned = value.lower().strip().lstrip(".")
        if cleaned not in {"md", "pdf", "docx", "doc", "html", "txt"}:
            raise ValueError("Format must be one of: pdf, docx, doc, md, html, txt")
        return cleaned


class LocalHistorySession(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    topic: str = Field(min_length=1, max_length=1000)
    depth: str = "standard"
    durationSeconds: float = 0
    sourceCount: int = 0
    queryCount: int = 0
    plan: Optional[dict | list] = None
    events: list = Field(default_factory=list)
    sources: list = Field(default_factory=list)
    report: str = ""
    createdAt: Optional[str] = None


class MergeHistoryRequest(BaseModel):
    source_client_id: str = Field(min_length=1, max_length=64)
    local_sessions: list[LocalHistorySession] = Field(default_factory=list, max_length=100)
