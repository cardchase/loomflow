"""
sports/soccer/engine/briefing_html_builder.py
========================================================================================
Institutional Dark-Mode HTML Renderer for Oracle vNext.4 Matchday Briefings
========================================================================================
Converts any canonical `<league>_upcoming_matchday_briefing.md` into a sleek,
self-contained, offline-ready `<league>_upcoming_matchday_briefing.html` matching the
Syndicate's dark institutional desk aesthetic (zero external CDN dependencies).

Usage:
    python -m sports.soccer.engine.briefing_html_builder <path/to/briefing.md> [...]
========================================================================================
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path
from typing import List


_CSS = """
:root {
  color-scheme: dark;
  --bg: #0f1117;
  --surface: #161922;
  --surface-alt: #1c202c;
  --border: #262b38;
  --border-strong: #32394a;
  --text: #e6eaf2;
  --text-muted: #9aa4b8;
  --accent: #38bdf8;
  --accent-soft: rgba(56, 189, 248, 0.14);
  --green: #34d399;
  --green-soft: rgba(52, 211, 153, 0.15);
  --amber: #fbbf24;
  --amber-soft: rgba(251, 191, 36, 0.15);
  --red: #f87171;
  --red-soft: rgba(248, 113, 113, 0.15);
  --code-bg: #202534;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  padding: 28px 24px 56px;
  background: var(--bg);
  color: var(--text);
  font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
  font-size: 14.5px;
  line-height: 1.62;
  -webkit-font-smoothing: antialiased;
}
.page {
  max-width: 1220px;
  margin: 0 auto;
}
.hero {
  background: linear-gradient(135deg, #171c28 0%, #121620 100%);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 24px 28px 20px;
  margin-bottom: 24px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
}
.hero h1 {
  margin: 0 0 12px;
  font-size: 24px;
  font-weight: 700;
  letter-spacing: -0.015em;
  color: #f8fafc;
}
.meta-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 13.5px;
  color: var(--text-muted);
}
.meta-list strong { color: var(--text); font-weight: 600; }
h2 {
  font-size: 18px;
  font-weight: 700;
  color: #f1f5f9;
  margin: 30px 0 14px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border);
  letter-spacing: -0.01em;
}
.table-wrap {
  width: 100%;
  overflow-x: auto;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  margin-bottom: 26px;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.25);
}
table {
  width: 100%;
  border-collapse: collapse;
  font-variant-numeric: tabular-nums;
  font-size: 13.2px;
}
thead th {
  background: var(--surface-alt);
  color: #cbd5e1;
  font-weight: 600;
  text-align: left;
  padding: 12px 13px;
  border-bottom: 1px solid var(--border-strong);
  white-space: nowrap;
}
thead th.center, tbody td.center { text-align: center; }
tbody td {
  padding: 12px 13px;
  border-bottom: 1px solid var(--border);
  vertical-align: middle;
  color: var(--text);
}
tbody tr:last-child td { border-bottom: none; }
tbody tr:hover { background: rgba(56, 189, 248, 0.05); }
tbody td.nowrap { white-space: nowrap; }
.match-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 16px;
}
.match-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-left: 3px solid var(--accent);
  border-radius: 12px;
  padding: 18px 22px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.22);
}
.match-card h3 {
  margin: 0 0 10px;
  font-size: 16.5px;
  font-weight: 700;
  color: #f8fafc;
}
.match-card ul, .section-card ul, .section-card ol {
  margin: 8px 0 0;
  padding-left: 20px;
}
.match-card li, .section-card li {
  margin-bottom: 6px;
  color: #d6dce8;
}
.match-card li strong, .section-card li strong { color: #f8fafc; }
.section-card {
  background: linear-gradient(135deg, #171d2a 0%, #151923 100%);
  border: 1px solid var(--border-strong);
  border-left: 3px solid var(--green);
  border-radius: 12px;
  padding: 18px 24px;
  margin-top: 10px;
}
code {
  background: var(--code-bg);
  color: #e2e8f0;
  border: 1px solid var(--border-strong);
  border-radius: 6px;
  padding: 1.5px 6px;
  font-family: "JetBrains Mono", "Cascadia Code", Consolas, monospace;
  font-size: 12.2px;
  white-space: nowrap;
}
a {
  color: var(--accent);
  text-decoration: none;
  border-bottom: 1px dotted rgba(56, 189, 248, 0.45);
}
a:hover { border-bottom-style: solid; }
.pill-w { color: var(--green); font-weight: 700; }
.pill-d { color: var(--amber); font-weight: 700; }
.pill-l { color: var(--red); font-weight: 700; }
.footer {
  margin-top: 34px;
  text-align: center;
  color: var(--text-muted);
  font-size: 12px;
}
"""


def _render_inline(text: str) -> str:
    """Renders Markdown inline formatting (links, code, bold, italic, W/D/L form) safely to HTML."""
    # Extract markdown links first so their URLs don't get mangled
    links: List[str] = []

    def _sub_link(m: re.Match) -> str:
        label = _render_inline(m.group(1))
        url = html.escape(m.group(2), quote=True)
        idx = len(links)
        links.append(f'<a href="{url}">{label}</a>')
        return f"@@LINK{idx}@@"

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _sub_link, text)

    # Extract inline code spans
    codes: List[str] = []

    def _sub_code(m: re.Match) -> str:
        raw = m.group(1)
        idx = len(codes)
        # Colorize W/D/L 5-game form strings inside code badges (e.g. "WLLWD / WDDWL" or "DWWWW")
        if re.fullmatch(r"[WDL]{5}(?:\s*/\s*[WDL]{5})?", raw):
            parts = []
            for ch in raw:
                if ch == "W":
                    parts.append('<span class="pill-w">W</span>')
                elif ch == "D":
                    parts.append('<span class="pill-d">D</span>')
                elif ch == "L":
                    parts.append('<span class="pill-l">L</span>')
                else:
                    parts.append(html.escape(ch))
            codes.append(f"<code>{''.join(parts)}</code>")
        else:
            codes.append(f"<code>{html.escape(raw)}</code>")
        return f"@@CODE{idx}@@"

    text = re.sub(r"`([^`]+)`", _sub_code, text)
    text = html.escape(text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)

    for idx, c_html in enumerate(codes):
        text = text.replace(f"@@CODE{idx}@@", c_html)
    for idx, l_html in enumerate(links):
        text = text.replace(f"@@LINK{idx}@@", l_html)
    return text


def _parse_table(lines: List[str], start: int) -> tuple[str, int]:
    header = [c.strip() for c in lines[start].strip().strip("|").split("|")]
    align_cells = [c.strip() for c in lines[start + 1].strip().strip("|").split("|")]
    aligns = ["center" if (a.startswith(":") and a.endswith(":")) else "" for a in align_cells]
    rows = []
    i = start + 2
    while i < len(lines) and lines[i].strip().startswith("|"):
        rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
        i += 1

    out = ['<div class="table-wrap"><table><thead><tr>']
    for col_i, h_cell in enumerate(header):
        cls = f' class="{aligns[col_i]}"' if col_i < len(aligns) and aligns[col_i] else ""
        out.append(f"<th{cls}>{_render_inline(h_cell)}</th>")
    out.append("</tr></thead><tbody>")
    for r in rows:
        out.append("<tr>")
        for col_i, cell in enumerate(r):
            cls_parts = []
            if col_i < len(aligns) and aligns[col_i]:
                cls_parts.append(aligns[col_i])
            if col_i in (0, 2, 3, 4, 5):
                cls_parts.append("nowrap")
            cls = f' class="{" ".join(cls_parts)}"' if cls_parts else ""
            out.append(f"<td{cls}>{_render_inline(cell)}</td>")
        out.append("</tr>")
    out.append("</tbody></table></div>")
    return "".join(out), i


def convert_markdown_briefing_to_html(md_path: Path, html_path: Path | None = None) -> Path:
    """Converts a canonical Matchday Briefing Markdown file into a styled standalone HTML file."""
    md_text = md_path.read_text(encoding="utf-8")
    lines = md_text.splitlines()
    title = "Oracle vNext.4 Matchday Briefing"
    for ln in lines:
        if ln.startswith("# "):
            title = ln[2:].strip()
            break

    body_parts: List[str] = []
    i = 0
    in_hero = False
    in_match_grid = False
    in_card = False
    in_section_card = False
    in_ul = False
    in_ol = False

    def _close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            body_parts.append("</ul>")
            in_ul = False
        if in_ol:
            body_parts.append("</ol>")
            in_ol = False

    def _close_card() -> None:
        nonlocal in_card, in_section_card
        _close_lists()
        if in_card:
            body_parts.append("</div>")
            in_card = False
        if in_section_card:
            body_parts.append("</div>")
            in_section_card = False

    while i < len(lines):
        raw = lines[i]
        s = raw.strip()

        if not s or s == "---":
            if in_hero and s == "---":
                body_parts.append("</div></div>")
                in_hero = False
            i += 1
            continue

        if s.startswith("# "):
            _close_card()
            body_parts.append(f'<div class="hero"><h1>{_render_inline(s[2:].strip())}</h1><div class="meta-list">')
            in_hero = True
            i += 1
            continue

        if in_hero and not s.startswith("## "):
            body_parts.append(f"<div>{_render_inline(s)}</div>")
            i += 1
            continue

        if s.startswith("## "):
            if in_hero:
                body_parts.append("</div></div>")
                in_hero = False
            _close_card()
            if in_match_grid:
                body_parts.append("</div>")
                in_match_grid = False
            heading = s[3:].strip()
            body_parts.append(f"<h2>{_render_inline(heading)}</h2>")
            if "Deep Read" in heading:
                body_parts.append('<div class="match-grid">')
                in_match_grid = True
            elif "Takeaways" in heading or "Watchlist" in heading or "Radar" in heading:
                body_parts.append('<div class="section-card">')
                in_section_card = True
            i += 1
            continue

        if s.startswith("### "):
            _close_card()
            if in_match_grid:
                body_parts.append(f'<div class="match-card"><h3>{_render_inline(s[4:].strip())}</h3>')
                in_card = True
            else:
                body_parts.append(f'<div class="section-card"><h3>{_render_inline(s[4:].strip())}</h3>')
                in_section_card = True
            i += 1
            continue

        # Markdown Table
        if s.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|") and "---" in lines[i + 1]:
            _close_lists()
            tbl_html, i = _parse_table(lines, i)
            body_parts.append(tbl_html)
            continue

        # Unordered bullet (including nested sub-bullets)
        if s.startswith("* ") or s.startswith("- "):
            if in_ol:
                body_parts.append("</ol>")
                in_ol = False
            if not in_ul:
                body_parts.append("<ul>")
                in_ul = True
            indent = len(raw) - len(raw.lstrip())
            style = ' style="margin-left:18px;list-style-type:circle;"' if indent >= 2 else ""
            body_parts.append(f"<li{style}>{_render_inline(s[2:].strip())}</li>")
            i += 1
            continue

        # Ordered bullet
        m_ol = re.match(r"^(\d+)\.\s+(.*)$", s)
        if m_ol:
            if in_ul:
                body_parts.append("</ul>")
                in_ul = False
            if not in_ol:
                body_parts.append("<ol>")
                in_ol = True
            body_parts.append(f"<li>{_render_inline(m_ol.group(2).strip())}</li>")
            i += 1
            continue

        _close_lists()
        body_parts.append(f"<p>{_render_inline(s)}</p>")
        i += 1

    if in_hero:
        body_parts.append("</div></div>")
    _close_card()
    if in_match_grid:
        body_parts.append("</div>")

    out_path = html_path or md_path.with_suffix(".html")
    doc = (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="utf-8" />\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1" />\n'
        f"  <title>{html.escape(title)}</title>\n"
        f"  <style>{_CSS}</style>\n"
        "</head>\n"
        "<body>\n"
        '  <main class="page">\n'
        f"    {''.join(body_parts)}\n"
        '    <div class="footer">Oracle Unified Single-Brain vNext.4 · Quantitative Soccer Syndicate</div>\n'
        "  </main>\n"
        "</body>\n"
        "</html>\n"
    )
    out_path.write_text(doc, encoding="utf-8")
    return out_path


def main(argv: List[str]) -> int:
    if not argv:
        print("Usage: python -m sports.soccer.engine.briefing_html_builder <briefing.md> [...]")
        return 1
    for p_str in argv:
        p = Path(p_str)
        out = convert_markdown_briefing_to_html(p)
        print(f"Generated HTML briefing: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
