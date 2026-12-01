import html
import io
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    ListFlowable,
    ListItem,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

EXPORT_MEDIA_TYPES = {
    "md": ("text/markdown; charset=utf-8", "md"),
    "pdf": ("application/pdf", "pdf"),
    "docx": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "docx",
    ),
    "doc": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "docx",
    ),
    "html": ("text/html; charset=utf-8", "html"),
    "txt": ("text/plain; charset=utf-8", "txt"),
}

_FONT_REGISTERED = False
_PDF_FONTS = {
    "regular": "Helvetica",
    "bold": "Helvetica-Bold",
    "italic": "Helvetica-Oblique",
    "mono": "Courier",
    "unicode": False,
}


def _ensure_pdf_fonts() -> dict[str, Any]:
    """Register a Unicode TrueType font family if available on the host OS."""
    global _FONT_REGISTERED
    if _FONT_REGISTERED:
        return _PDF_FONTS
    _FONT_REGISTERED = True

    candidates = [
        # Linux / Render
        (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        ),
        (
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        ),
        # Windows
        (
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/ariali.ttf",
            "C:/Windows/Fonts/cour.ttf",
        ),
        (
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/segoeuii.ttf",
            "C:/Windows/Fonts/consola.ttf",
        ),
    ]

    for reg, bold, ital, mono in candidates:
        if Path(reg).is_file() and Path(bold).is_file():
            try:
                pdfmetrics.registerFont(TTFont("DocSans", reg))
                pdfmetrics.registerFont(TTFont("DocSans-Bold", bold))
                _PDF_FONTS["regular"] = "DocSans"
                _PDF_FONTS["bold"] = "DocSans-Bold"
                if Path(ital).is_file():
                    pdfmetrics.registerFont(TTFont("DocSans-Italic", ital))
                    _PDF_FONTS["italic"] = "DocSans-Italic"
                else:
                    _PDF_FONTS["italic"] = "DocSans"
                if Path(mono).is_file():
                    pdfmetrics.registerFont(TTFont("DocMono", mono))
                    _PDF_FONTS["mono"] = "DocMono"
                _PDF_FONTS["unicode"] = True
                break
            except Exception:
                continue
    return _PDF_FONTS


def _pdf_safe_text(text: str, unicode_ok: bool) -> str:
    """Ensure text won't render missing-glyph boxes when falling back to Type1 fonts."""
    if unicode_ok:
        return text
    replacements = {
        "₹": "INR ",
        "€": "EUR ",
        "£": "GBP ",
        "—": "--",
        "–": "-",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "•": "*",
        "→": "->",
        "←": "<-",
        "…": "...",
        "≥": ">=",
        "≤": "<=",
        "×": "x",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def safe_filename(title: str, ext: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", (title or "research-report").lower()).strip("-")
    slug = slug[:60] or "research-report"
    return f"{slug}.{ext}"


def _is_table_divider(line: str) -> bool:
    stripped = line.strip()
    if "|" not in stripped:
        return False
    cells = [c.strip() for c in stripped.strip("|").split("|")]
    return bool(cells) and all(re.match(r"^:?-{2,}:?$", c) for c in cells if c or len(cells) == 1)


def _split_table_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_markdown_blocks(markdown_text: str) -> list[dict[str, Any]]:
    """Parse common Markdown constructs into structured document blocks."""
    lines = (markdown_text or "").replace("\r\n", "\n").split("\n")
    blocks: list[dict[str, Any]] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            blocks.append({"type": "code", "lang": lang, "text": "\n".join(code_lines)})
            continue

        # Horizontal rule
        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", stripped):
            blocks.append({"type": "hr"})
            i += 1
            continue

        # ATX Heading
        heading_match = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if heading_match:
            blocks.append({
                "type": "heading",
                "level": len(heading_match.group(1)),
                "text": heading_match.group(2).strip(),
            })
            i += 1
            continue

        # Markdown Table
        if "|" in stripped and i + 1 < n and _is_table_divider(lines[i + 1]):
            headers = _split_table_row(stripped)
            i += 2
            rows = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                row = _split_table_row(lines[i])
                if len(row) < len(headers):
                    row.extend([""] * (len(headers) - len(row)))
                rows.append(row[:len(headers)])
                i += 1
            blocks.append({"type": "table", "headers": headers, "rows": rows})
            continue

        # Blockquote
        if stripped.startswith(">"):
            quote_lines = []
            while i < n and lines[i].strip().startswith(">"):
                quote_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            blocks.append({"type": "blockquote", "text": " ".join(quote_lines)})
            continue

        # Unordered list
        if re.match(r"^[-*+]\s+", stripped):
            items = []
            while i < n and re.match(r"^\s*[-*+]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*+]\s+", "", lines[i]).strip())
                i += 1
            blocks.append({"type": "ul", "items": items})
            continue

        # Ordered list
        if re.match(r"^\d+[.)]\s+", stripped):
            items = []
            while i < n and re.match(r"^\s*\d+[.)]\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+[.)]\s+", "", lines[i]).strip())
                i += 1
            blocks.append({"type": "ol", "items": items})
            continue

        # Paragraph
        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith("#")
                or nxt.startswith("```")
                or nxt.startswith(">")
                or re.match(r"^(-{3,}|\*{3,}|_{3,})$", nxt)
                or re.match(r"^[-*+]\s+", nxt)
                or re.match(r"^\d+[.)]\s+", nxt)
                or ("|" in nxt and i + 1 < n and _is_table_divider(lines[i + 1]))
            ):
                break
            para_lines.append(nxt)
            i += 1
        blocks.append({"type": "paragraph", "text": " ".join(para_lines)})

    return blocks


_INLINE_TOKEN_RE = re.compile(
    r"(`[^`]+`|\*\*[^*]+\*\*|__[^_]+__|(?<!\*)\*[^*\n]+\*(?!\*)|\[([^\]]+)\]\((https?://[^)]+)\)|\[((?:S?\d+)(?:\s*,\s*S?\d+)*)\])"
)


def _format_cite_numbers(raw_group: str) -> str:
    nums = [re.sub(r"^S", "", part.strip()) for part in raw_group.split(",")]
    return ", ".join(n for n in nums if n)


def _tokenize_inline(text: str) -> list[tuple[str, str, str]]:
    """Return list of (kind, content, extra) tokens from inline Markdown."""
    tokens: list[tuple[str, str, str]] = []
    pos = 0
    for match in _INLINE_TOKEN_RE.finditer(text):
        if match.start() > pos:
            tokens.append(("text", text[pos:match.start()], ""))
        raw = match.group(0)
        if raw.startswith("`"):
            tokens.append(("code", raw[1:-1], ""))
        elif raw.startswith("**") or raw.startswith("__"):
            tokens.append(("bold", raw[2:-2], ""))
        elif raw.startswith("*"):
            tokens.append(("italic", raw[1:-1], ""))
        elif match.group(2) and match.group(3):
            tokens.append(("link", match.group(2), match.group(3)))
        elif match.group(4):
            tokens.append(("cite", _format_cite_numbers(match.group(4)), ""))
        pos = match.end()
    if pos < len(text):
        tokens.append(("text", text[pos:], ""))
    return tokens


def _to_reportlab_markup(text: str, mono_font: str, unicode_ok: bool) -> str:
    parts = []
    for kind, content, extra in _tokenize_inline(_pdf_safe_text(text, unicode_ok)):
        escaped = xml_escape(content)
        if kind == "bold":
            parts.append(f"<b>{escaped}</b>")
        elif kind == "italic":
            parts.append(f"<i>{escaped}</i>")
        elif kind == "code":
            parts.append(f'<font name="{mono_font}" backColor="#F1F3F9">{escaped}</font>')
        elif kind == "link":
            href = xml_escape(_pdf_safe_text(extra, unicode_ok), {'"': "&quot;"})
            parts.append(f'<link href="{href}" color="#4F46E5"><u>{escaped}</u></link>')
        elif kind == "cite":
            parts.append(f'<super rise="3" size="6.8"><font color="#6B7280"> {escaped}</font></super>')
        else:
            parts.append(escaped)
    return "".join(parts)


def _add_docx_inline_runs(paragraph, text: str) -> None:
    for kind, content, extra in _tokenize_inline(text):
        if kind == "bold":
            run = paragraph.add_run(content)
            run.bold = True
        elif kind == "italic":
            run = paragraph.add_run(content)
            run.italic = True
        elif kind == "code":
            run = paragraph.add_run(content)
            run.font.name = "Consolas"
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(0x37, 0x30, 0xA3)
        elif kind == "link":
            run = paragraph.add_run(f"{content} ({extra})")
            run.font.color.rgb = RGBColor(0x4F, 0x46, 0xE5)
            run.underline = True
        elif kind == "cite":
            run = paragraph.add_run(f" {content}")
            run.font.superscript = True
            run.font.size = Pt(8)
            run.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)
        else:
            paragraph.add_run(content)


def _clean_citations_markdown(markdown_text: str) -> str:
    """Normalize [S1, S2] style citations into subtle [1, 2] and clean list items."""
    text = re.sub(
        r"\[((?:S\d+)(?:\s*,\s*S\d+)*)\]",
        lambda m: f"[{_format_cite_numbers(m.group(1))}]",
        markdown_text or "",
    )
    text = re.sub(
        r"^(\s*[-*]\s+)\[S?(\d+)\]\s+",
        r"\2. ",
        text,
        flags=re.MULTILINE,
    )
    return text


def _append_sources_markdown(markdown_text: str, sources: list[dict[str, Any]]) -> str:
    cleaned = _clean_citations_markdown(markdown_text)
    if not sources:
        return cleaned
    if re.search(r"^#{1,3}\s+Sources\b", cleaned, flags=re.IGNORECASE | re.MULTILINE):
        return cleaned
    lines = [cleaned.rstrip(), "", "---", "", "# Sources", ""]
    for idx, src in enumerate(sources, start=1):
        sid = re.sub(r"^S", "", str(src.get("id") or idx))
        title = src.get("title", "Untitled")
        url = src.get("url", "")
        lines.append(f"{sid}. [{title}]({url})" if url else f"{sid}. {title}")
    return "\n".join(lines)


def export_markdown(title: str, markdown_text: str, sources: list[dict[str, Any]]) -> bytes:
    header = ""
    if title and not markdown_text.lstrip().startswith(f"# {title}"):
        generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        header = f"# {title}\n\n> Generated by Web Research Agent · {generated}\n\n"
    body = _append_sources_markdown(markdown_text, sources)
    return (header + body).encode("utf-8")


def export_txt(title: str, markdown_text: str, sources: list[dict[str, Any]]) -> bytes:
    blocks = parse_markdown_blocks(_append_sources_markdown(markdown_text, sources))
    lines = []
    if title:
        lines.extend([title.upper(), "=" * min(len(title), 72), ""])
    for block in blocks:
        btype = block["type"]
        if btype == "heading":
            txt = re.sub(r"[*_`]", "", block["text"])
            lines.append(txt)
            lines.append(("=" if block["level"] == 1 else "-") * min(len(txt), 60))
            lines.append("")
        elif btype == "paragraph":
            lines.append(re.sub(r"\*\*|__|\*|`|\[([^\]]+)\]\(([^)]+)\)", r"\1", block["text"]))
            lines.append("")
        elif btype == "blockquote":
            lines.append(f"  > {block['text']}")
            lines.append("")
        elif btype == "code":
            lines.extend([block["text"], ""])
        elif btype == "hr":
            lines.extend(["-" * 60, ""])
        elif btype == "ul":
            for item in block["items"]:
                lines.append(f"  * {re.sub(r'[*_`]', '', item)}")
            lines.append("")
        elif btype == "ol":
            for idx, item in enumerate(block["items"], start=1):
                lines.append(f"  {idx}. {re.sub(r'[*_`]', '', item)}")
            lines.append("")
        elif btype == "table":
            headers = block["headers"]
            lines.append(" | ".join(headers))
            lines.append("-+-".join("-" * max(len(h), 6) for h in headers))
            for row in block["rows"]:
                lines.append(" | ".join(row))
            lines.append("")
    return "\n".join(lines).encode("utf-8")


def export_html(title: str, markdown_text: str, sources: list[dict[str, Any]]) -> bytes:
    blocks = parse_markdown_blocks(_append_sources_markdown(markdown_text, sources))

    def render_inline(text: str) -> str:
        out = []
        for kind, content, extra in _tokenize_inline(text):
            esc = html.escape(content)
            if kind == "bold":
                out.append(f"<strong>{esc}</strong>")
            elif kind == "italic":
                out.append(f"<em>{esc}</em>")
            elif kind == "code":
                out.append(f"<code>{esc}</code>")
            elif kind == "link":
                out.append(f'<a href="{html.escape(extra, quote=True)}" target="_blank" rel="noopener">{esc}</a>')
            elif kind == "cite":
                out.append(f'<sup class="cite">{esc}</sup>')
            else:
                out.append(esc)
        return "".join(out)

    body_parts = []
    for block in blocks:
        btype = block["type"]
        if btype == "heading":
            lvl = block["level"]
            body_parts.append(f"<h{lvl}>{render_inline(block['text'])}</h{lvl}>")
        elif btype == "paragraph":
            body_parts.append(f"<p>{render_inline(block['text'])}</p>")
        elif btype == "blockquote":
            body_parts.append(f"<blockquote>{render_inline(block['text'])}</blockquote>")
        elif btype == "code":
            body_parts.append(f"<pre><code>{html.escape(block['text'])}</code></pre>")
        elif btype == "hr":
            body_parts.append("<hr>")
        elif btype == "ul":
            lis = "".join(f"<li>{render_inline(item)}</li>" for item in block["items"])
            body_parts.append(f"<ul>{lis}</ul>")
        elif btype == "ol":
            lis = "".join(f"<li>{render_inline(item)}</li>" for item in block["items"])
            body_parts.append(f"<ol>{lis}</ol>")
        elif btype == "table":
            ths = "".join(f"<th>{render_inline(h)}</th>" for h in block["headers"])
            trs = "".join(
                "<tr>" + "".join(f"<td>{render_inline(c)}</td>" for c in row) + "</tr>"
                for row in block["rows"]
            )
            body_parts.append(f"<table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table>")

    generated = datetime.now(timezone.utc).strftime("%B %d, %Y · %H:%M UTC")
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title or "Research Report")}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #18181b; background: #fafafa; margin: 0; padding: 40px 20px; line-height: 1.7; }}
    .page {{ max-width: 860px; margin: 0 auto; background: #fff; padding: 48px 56px; border-radius: 12px; box-shadow: 0 4px 24px rgba(0,0,0,.06); }}
    .meta {{ color: #6366f1; font-size: 12px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; margin-bottom: 8px; }}
    .doc-title {{ font-size: 28px; line-height: 1.25; margin: 0 0 8px; color: #09090b; }}
    .submeta {{ color: #71717a; font-size: 13px; margin-bottom: 28px; padding-bottom: 18px; border-bottom: 1px solid #e4e4e7; }}
    h1 {{ font-size: 22px; margin: 28px 0 12px; color: #111827; }}
    h2 {{ font-size: 18px; margin: 24px 0 10px; color: #1f2937; }}
    h3 {{ font-size: 15px; margin: 18px 0 8px; color: #374151; }}
    p {{ margin: 0 0 14px; }}
    ul, ol {{ margin: 0 0 16px; padding-left: 24px; }}
    li {{ margin-bottom: 6px; }}
    blockquote {{ border-left: 3px solid #6366f1; margin: 16px 0; padding: 8px 16px; background: #f5f7ff; color: #3f3f46; }}
    code {{ background: #f4f4f5; padding: 2px 5px; border-radius: 4px; font-size: 0.9em; }}
    pre {{ background: #18181b; color: #f4f4f5; padding: 14px 16px; border-radius: 8px; overflow-x: auto; }}
    pre code {{ background: transparent; padding: 0; color: inherit; }}
    hr {{ border: 0; border-top: 1px solid #e4e4e7; margin: 24px 0; }}
    table {{ width: 100%; border-collapse: collapse; margin: 18px 0; font-size: 13.5px; }}
    th, td {{ border: 1px solid #e4e4e7; padding: 9px 12px; text-align: left; vertical-align: top; }}
    th {{ background: #f4f4f9; font-weight: 600; color: #1e1b4b; }}
    tr:nth-child(even) td {{ background: #fafafa; }}
    a {{ color: #4f46e5; }}
    sup.cite {{ font-size: 0.72em; color: #6b7280; margin-left: 2px; font-weight: 500; }}
    @media print {{ body {{ background: #fff; padding: 0; }} .page {{ box-shadow: none; padding: 24px; }} }}
  </style>
</head>
<body>
  <article class="page">
    <div class="meta">Web Research Agent Report</div>
    <h1 class="doc-title">{html.escape(title or "Research Report")}</h1>
    <div class="submeta">Generated {generated} · {len(sources)} cited sources</div>
    {"".join(body_parts)}
  </article>
</body>
</html>"""
    return doc.encode("utf-8")


def export_pdf(title: str, markdown_text: str, sources: list[dict[str, Any]]) -> bytes:
    fonts = _ensure_pdf_fonts()
    u_ok = fonts["unicode"]
    reg = fonts["regular"]
    bold = fonts["bold"]
    italic = fonts["italic"]
    mono = fonts["mono"]

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=_pdf_safe_text(title or "Web Research Agent Report", u_ok),
        author="Web Research Agent",
    )

    base = getSampleStyleSheet()
    styles = {
        "eyebrow": ParagraphStyle(
            "Eyebrow", parent=base["Normal"], fontName=bold, fontSize=8.5,
            textColor=colors.HexColor("#5B4FE8"), spaceAfter=4
        ),
        "doc_title": ParagraphStyle(
            "DocTitle", parent=base["Title"], fontName=bold, fontSize=20,
            leading=25, textColor=colors.HexColor("#111827"), spaceAfter=6, alignment=0
        ),
        "meta": ParagraphStyle(
            "Meta", parent=base["Normal"], fontName=reg, fontSize=9,
            textColor=colors.HexColor("#6B7280"), spaceAfter=12
        ),
        "h1": ParagraphStyle(
            "H1", parent=base["Heading1"], fontName=bold, fontSize=15,
            leading=20, textColor=colors.HexColor("#1E1B4B"), spaceBefore=14, spaceAfter=6
        ),
        "h2": ParagraphStyle(
            "H2", parent=base["Heading2"], fontName=bold, fontSize=12.5,
            leading=17, textColor=colors.HexColor("#1F2937"), spaceBefore=11, spaceAfter=5
        ),
        "h3": ParagraphStyle(
            "H3", parent=base["Heading3"], fontName=bold, fontSize=11,
            leading=15, textColor=colors.HexColor("#374151"), spaceBefore=8, spaceAfter=4
        ),
        "body": ParagraphStyle(
            "Body", parent=base["Normal"], fontName=reg, fontSize=10,
            leading=15, textColor=colors.HexColor("#1F2937"), spaceAfter=7
        ),
        "quote": ParagraphStyle(
            "Quote", parent=base["Normal"], fontName=italic, fontSize=9.8,
            leading=14.5, textColor=colors.HexColor("#374151"),
            leftIndent=12, borderPadding=6, backColor=colors.HexColor("#F5F7FF"), spaceAfter=8
        ),
        "code": ParagraphStyle(
            "Code", parent=base["Code"], fontName=mono, fontSize=8.5,
            leading=12, textColor=colors.HexColor("#111827"),
            backColor=colors.HexColor("#F3F4F6"), leftIndent=8, rightIndent=8,
            spaceBefore=4, spaceAfter=8
        ),
        "cell": ParagraphStyle(
            "Cell", parent=base["Normal"], fontName=reg, fontSize=8.2,
            leading=11.5, textColor=colors.HexColor("#1F2937")
        ),
        "cell_hdr": ParagraphStyle(
            "CellHdr", parent=base["Normal"], fontName=bold, fontSize=8.4,
            leading=11.5, textColor=colors.HexColor("#1E1B4B")
        ),
    }

    story = []
    story.append(Paragraph("WEB RESEARCH AGENT REPORT", styles["eyebrow"]))
    story.append(Paragraph(xml_escape(_pdf_safe_text(title or "Research Report", u_ok)), styles["doc_title"]))
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story.append(Paragraph(f"Generated {generated}  |  {len(sources)} sources", styles["meta"]))
    story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#E5E7EB"), spaceAfter=10))

    blocks = parse_markdown_blocks(_append_sources_markdown(markdown_text, sources))
    avail_width = doc.width

    for block in blocks:
        btype = block["type"]
        if btype == "heading":
            lvl = min(block["level"], 3)
            key = f"h{lvl}"
            story.append(Paragraph(_to_reportlab_markup(block["text"], mono, u_ok), styles[key]))
        elif btype == "paragraph":
            story.append(Paragraph(_to_reportlab_markup(block["text"], mono, u_ok), styles["body"]))
        elif btype == "blockquote":
            story.append(Paragraph(_to_reportlab_markup(block["text"], mono, u_ok), styles["quote"]))
        elif btype == "code":
            story.append(Preformatted(_pdf_safe_text(block["text"], u_ok), styles["code"]))
        elif btype == "hr":
            story.append(Spacer(1, 4))
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#E5E7EB"), spaceAfter=8))
        elif btype in {"ul", "ol"}:
            bullet_type = "bullet" if btype == "ul" else "1"
            items = [
                ListItem(
                    Paragraph(_to_reportlab_markup(item, mono, u_ok), styles["body"]),
                    leftIndent=14,
                )
                for item in block["items"]
            ]
            story.append(ListFlowable(items, bulletType=bullet_type, leftIndent=14, spaceAfter=6))
        elif btype == "table":
            headers = block["headers"]
            col_count = max(1, len(headers))
            col_width = avail_width / col_count
            table_data = [[
                Paragraph(_to_reportlab_markup(h, mono, u_ok), styles["cell_hdr"])
                for h in headers
            ]]
            for row in block["rows"]:
                table_data.append([
                    Paragraph(_to_reportlab_markup(cell, mono, u_ok), styles["cell"])
                    for cell in row
                ])
            tbl = Table(table_data, colWidths=[col_width] * col_count, repeatRows=1)
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF2FF")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D1D5DB")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
            ]))
            story.append(Spacer(1, 4))
            story.append(tbl)
            story.append(Spacer(1, 10))

    def _draw_footer(canvas, doc_obj):
        canvas.saveState()
        canvas.setFont(reg, 8)
        canvas.setFillColor(colors.HexColor("#9CA3AF"))
        canvas.drawRightString(A4[0] - 18 * mm, 11 * mm, f"Page {doc_obj.page}")
        canvas.drawString(18 * mm, 11 * mm, "Web Research Agent")
        canvas.restoreState()

    doc.build(story, onFirstPage=_draw_footer, onLaterPages=_draw_footer)
    return buffer.getvalue()


def _set_cell_shading(cell, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def export_docx(title: str, markdown_text: str, sources: list[dict[str, Any]]) -> bytes:
    document = Document()
    for section in document.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.85)
        section.right_margin = Inches(0.85)

    normal_style = document.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10.5)
    normal_style.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)

    eyebrow = document.add_paragraph()
    eyebrow.paragraph_format.space_after = Pt(2)
    er = eyebrow.add_run("WEB RESEARCH AGENT REPORT")
    er.bold = True
    er.font.size = Pt(8.5)
    er.font.color.rgb = RGBColor(0x5B, 0x4F, 0xE8)

    title_p = document.add_paragraph()
    title_p.paragraph_format.space_after = Pt(4)
    tr = title_p.add_run(title or "Research Report")
    tr.bold = True
    tr.font.size = Pt(20)
    tr.font.color.rgb = RGBColor(0x11, 0x18, 0x27)

    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    meta_p = document.add_paragraph()
    meta_p.paragraph_format.space_after = Pt(12)
    mr = meta_p.add_run(f"Generated {generated} · {len(sources)} cited sources")
    mr.font.size = Pt(9.5)
    mr.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)

    blocks = parse_markdown_blocks(_append_sources_markdown(markdown_text, sources))
    for block in blocks:
        btype = block["type"]
        if btype == "heading":
            lvl = min(block["level"], 3)
            h = document.add_heading(level=lvl)
            _add_docx_inline_runs(h, block["text"])
        elif btype == "paragraph":
            p = document.add_paragraph()
            p.paragraph_format.space_after = Pt(6)
            _add_docx_inline_runs(p, block["text"])
        elif btype == "blockquote":
            p = document.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.25)
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run(block["text"])
            run.italic = True
            run.font.color.rgb = RGBColor(0x4B, 0x55, 0x63)
        elif btype == "code":
            p = document.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.2)
            run = p.add_run(block["text"])
            run.font.name = "Consolas"
            run.font.size = Pt(9)
        elif btype == "hr":
            p = document.add_paragraph()
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            pBdr = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "6")
            bottom.set(qn("w:space"), "1")
            bottom.set(qn("w:color"), "E5E7EB")
            pBdr.append(bottom)
            p._p.get_or_add_pPr().append(pBdr)
        elif btype in {"ul", "ol"}:
            style_name = "List Bullet" if btype == "ul" else "List Number"
            for item in block["items"]:
                p = document.add_paragraph(style=style_name)
                p.paragraph_format.space_after = Pt(3)
                _add_docx_inline_runs(p, item)
        elif btype == "table":
            headers = block["headers"]
            rows = block["rows"]
            table = document.add_table(rows=1 + len(rows), cols=len(headers))
            table.style = "Table Grid"
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            for col_idx, heading in enumerate(headers):
                cell = table.rows[0].cells[col_idx]
                _set_cell_shading(cell, "EEF2FF")
                cell.paragraphs[0].paragraph_format.space_after = Pt(2)
                run = cell.paragraphs[0].add_run(re.sub(r"[*_`]", "", heading))
                run.bold = True
                run.font.size = Pt(9.5)
                run.font.color.rgb = RGBColor(0x1E, 0x1B, 0x4B)
            for r_idx, row in enumerate(rows, start=1):
                for col_idx, val in enumerate(row):
                    cell = table.rows[r_idx].cells[col_idx]
                    if r_idx % 2 == 0:
                        _set_cell_shading(cell, "F9FAFB")
                    cell.paragraphs[0].paragraph_format.space_after = Pt(2)
                    _add_docx_inline_runs(cell.paragraphs[0], val)
                    for run in cell.paragraphs[0].runs:
                        run.font.size = Pt(9)
            document.add_paragraph()

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def render_export(
    fmt: str,
    title: str,
    markdown_text: str,
    sources: list[dict[str, Any]] | None = None,
) -> tuple[bytes, str, str]:
    """Return (file_bytes, media_type, download_filename) for a requested format."""
    fmt_key = (fmt or "md").lower().strip().lstrip(".")
    if fmt_key not in EXPORT_MEDIA_TYPES:
        raise ValueError(f"Unsupported export format: {fmt}")

    media_type, ext = EXPORT_MEDIA_TYPES[fmt_key]
    clean_sources = sources or []
    filename = safe_filename(title, ext)

    if fmt_key == "md":
        content = export_markdown(title, markdown_text, clean_sources)
    elif fmt_key == "txt":
        content = export_txt(title, markdown_text, clean_sources)
    elif fmt_key == "html":
        content = export_html(title, markdown_text, clean_sources)
    elif fmt_key == "pdf":
        content = export_pdf(title, markdown_text, clean_sources)
    elif fmt_key in {"docx", "doc"}:
        content = export_docx(title, markdown_text, clean_sources)
    else:
        raise ValueError(f"Unsupported export format: {fmt}")

    return content, media_type, filename
