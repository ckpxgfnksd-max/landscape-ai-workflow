#!/usr/bin/env python3
"""
Build landscape.html from landscape.md.

Single-file output, no CDN deps. Mirrors grapeot's landscape pattern:
- Collapsible sections (native <details>)
- [FACT] / [OPINION] tag pills
- Distinct styling for debates
- Inline CSS + JS

Usage:
    python3 build.py [path-to-landscape.md] [path-to-output.html]

Defaults to landscape.md → landscape.html in the same directory.
"""
import re
import sys
from pathlib import Path

import markdown

HERE = Path(__file__).parent

CSS = """
:root {
  --bg: #fafaf8;
  --fg: #1a1a1a;
  --muted: #666;
  --accent: #2563eb;
  --fact-bg: #dcfce7;
  --fact-fg: #166534;
  --opinion-bg: #fef3c7;
  --opinion-fg: #92400e;
  --debate-bg: #f3f4f6;
  --border: #e5e7eb;
  --code-bg: #f1f5f9;
}
* { box-sizing: border-box; }
body {
  margin: 0; padding: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", sans-serif;
  background: var(--bg); color: var(--fg);
  line-height: 1.6; font-size: 16px;
}
.wrap { max-width: 780px; margin: 0 auto; padding: 2rem 1.25rem 6rem; }
header { padding-bottom: 1.5rem; border-bottom: 1px solid var(--border); margin-bottom: 2rem; }
header h1 { font-size: 1.85rem; margin: 0 0 0.25rem; letter-spacing: -0.01em; }
.meta { color: var(--muted); font-size: 0.9rem; margin: 0.25rem 0 0.75rem; }
header blockquote {
  border-left: 3px solid var(--border);
  margin: 1rem 0 0; padding: 0.25rem 1rem;
  color: var(--muted); font-size: 0.95rem;
}
header blockquote p { margin: 0.5rem 0; }
.toolbar {
  display: flex; gap: 0.5rem; flex-wrap: wrap;
  margin: 1rem 0 2rem; font-size: 0.85rem;
}
.toolbar button {
  background: white; border: 1px solid var(--border); cursor: pointer;
  padding: 0.35rem 0.75rem; border-radius: 6px; font-size: 0.85rem;
  font-family: inherit; color: var(--fg);
}
.toolbar button:hover { background: var(--code-bg); }
h2 {
  font-size: 1.35rem; margin: 3rem 0 0.5rem;
  letter-spacing: -0.005em; padding-top: 1rem;
  border-top: 1px solid var(--border);
}
h2:first-of-type { border-top: none; padding-top: 0; }
.cluster-intro { color: var(--muted); margin: 0 0 1.5rem; font-size: 0.95rem; }
.entry {
  background: white; border: 1px solid var(--border); border-radius: 8px;
  margin: 0.75rem 0; padding: 0;
}
.entry > summary {
  padding: 0.85rem 1rem; cursor: pointer; font-weight: 600;
  display: flex; align-items: center; gap: 0.5rem;
  list-style: none; user-select: none;
}
.entry > summary::-webkit-details-marker { display: none; }
.entry > summary::before {
  content: '▸'; font-size: 0.75rem; color: var(--muted);
  transition: transform 0.15s ease;
  flex-shrink: 0;
}
.entry[open] > summary::before { transform: rotate(90deg); }
.entry .body {
  padding: 0 1rem 1rem 1.85rem;
  color: var(--fg);
}
.entry .body p { margin: 0.5rem 0; }
.entry .body p:first-child { margin-top: 0; }
.entry .source {
  color: var(--muted); font-size: 0.85rem;
  margin-top: 0.75rem; padding-top: 0.5rem;
  border-top: 1px dashed var(--border);
  word-break: break-word;
}
.tag {
  display: inline-block; padding: 0.1rem 0.5rem;
  font-size: 0.7rem; font-weight: 700; letter-spacing: 0.04em;
  border-radius: 4px; vertical-align: middle;
}
.tag.fact { background: var(--fact-bg); color: var(--fact-fg); }
.tag.opinion { background: var(--opinion-bg); color: var(--opinion-fg); }
.cn-title { color: var(--muted); font-weight: 500; }
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
code {
  background: var(--code-bg); padding: 0.1rem 0.35rem;
  border-radius: 3px; font-size: 0.88em;
  font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
}
table { border-collapse: collapse; margin: 1rem 0; font-size: 0.92rem; }
th, td { padding: 0.5rem 0.75rem; border: 1px solid var(--border); text-align: left; }
th { background: var(--code-bg); }
.reading-paths {
  background: white; border: 1px solid var(--border); border-radius: 8px;
  padding: 0.5rem 1rem; margin: 1rem 0 2rem;
}
.reading-paths details { padding: 0.5rem 0; }
.reading-paths summary { cursor: pointer; font-weight: 600; }
.reading-paths p, .reading-paths ul { margin: 0.5rem 0; }
.debate {
  background: var(--debate-bg); border: 1px solid var(--border); border-radius: 8px;
  margin: 0.75rem 0; padding: 0;
}
.debate > summary {
  padding: 0.85rem 1rem; cursor: pointer; font-weight: 600;
  list-style: none;
}
.debate > summary::-webkit-details-marker { display: none; }
.debate > summary::before {
  content: '▸'; font-size: 0.75rem; color: var(--muted);
  margin-right: 0.5rem;
  display: inline-block; transition: transform 0.15s ease;
}
.debate[open] > summary::before { transform: rotate(90deg); }
.debate .positions { padding: 0 1rem 1rem; }
.position {
  background: white; border-left: 3px solid var(--accent);
  margin: 0.5rem 0; padding: 0.75rem 1rem; border-radius: 4px;
}
.position h4 { margin: 0 0 0.5rem; font-size: 0.95rem; color: var(--accent); }
.position p { margin: 0; font-size: 0.95rem; }
hr { border: none; border-top: 1px solid var(--border); margin: 2rem 0; }
footer {
  margin-top: 4rem; padding-top: 1.5rem;
  border-top: 1px solid var(--border);
  color: var(--muted); font-size: 0.85rem;
}
footer p { margin: 0.4rem 0; }
@media (max-width: 600px) {
  .wrap { padding: 1.25rem 1rem 4rem; }
  header h1 { font-size: 1.5rem; }
  h2 { font-size: 1.15rem; }
}
"""

JS = """
const expandAll = () => document.querySelectorAll('details').forEach(d => d.open = true);
const collapseAll = () => document.querySelectorAll('details').forEach(d => d.open = false);
document.getElementById('btn-expand').addEventListener('click', expandAll);
document.getElementById('btn-collapse').addEventListener('click', collapseAll);
"""


def parse_landscape(md_text: str) -> dict:
    """Split landscape.md into structural parts."""
    parts = {
        "title": "",
        "header_block": "",
        "reading_paths_md": "",
        "clusters": [],
        "debates": [],
        "footer_md": "",
    }

    lines = md_text.split("\n")
    i = 0

    # Title (first H1)
    while i < len(lines):
        if lines[i].startswith("# "):
            parts["title"] = lines[i][2:].strip()
            i += 1
            break
        i += 1

    # Header block: everything until first "## Reading paths"
    header_lines = []
    while i < len(lines) and not lines[i].startswith("## Reading paths"):
        header_lines.append(lines[i])
        i += 1
    parts["header_block"] = "\n".join(header_lines).strip()

    # Reading paths section
    if i < len(lines) and lines[i].startswith("## Reading paths"):
        i += 1
        rp_lines = []
        while i < len(lines) and not (lines[i].startswith("## ") or lines[i].startswith("---")):
            rp_lines.append(lines[i])
            i += 1
        parts["reading_paths_md"] = "\n".join(rp_lines).strip()

    # Skip horizontal rules
    while i < len(lines) and (lines[i].strip() == "" or lines[i].strip() == "---"):
        i += 1

    # Clusters (H2: "1." through "6.")
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^## (\d+)\. (.+)$", line)
        if m:
            cluster_num = int(m.group(1))
            cluster_title = m.group(2).strip()
            i += 1
            # intro block until first H3
            intro_lines = []
            while i < len(lines) and not lines[i].startswith("### "):
                intro_lines.append(lines[i])
                i += 1
            intro_md = "\n".join(intro_lines).strip()

            # Entries (H3)
            entries = []
            while i < len(lines):
                eh = re.match(r"^### (\d+)\.(\d+) (.+)$", lines[i])
                if not eh:
                    break
                e_id = f"{eh.group(1)}.{eh.group(2)}"
                e_title_raw = eh.group(3).strip()
                i += 1
                body_lines = []
                while i < len(lines) and not (lines[i].startswith("### ") or lines[i].startswith("## ") or lines[i].strip() == "---"):
                    body_lines.append(lines[i])
                    i += 1
                entries.append({
                    "id": e_id,
                    "title": e_title_raw,
                    "body_md": "\n".join(body_lines).strip(),
                })
            parts["clusters"].append({
                "num": cluster_num,
                "title": cluster_title,
                "intro_md": intro_md,
                "entries": entries,
            })
            # Skip --- between sections
            while i < len(lines) and lines[i].strip() == "---":
                i += 1
            continue

        # Debates section H2
        if line.startswith("## Active Debates"):
            i += 1
            while i < len(lines):
                dh = re.match(r"^### (D\d+)\. (.+)$", lines[i])
                if not dh:
                    if lines[i].startswith("## "):
                        break
                    i += 1
                    continue
                d_id = dh.group(1)
                d_title = dh.group(2).strip()
                i += 1
                # positions: lines starting with **Name (...)** or other markdown patterns
                # We treat each ** ... ** opening line as a new position header, followed by prose until next or end
                positions = []
                current = None
                while i < len(lines):
                    if re.match(r"^### ", lines[i]) or lines[i].startswith("## "):
                        break
                    if lines[i].strip() == "---":
                        i += 1
                        continue
                    pm = re.match(r"^\*\*(.+?)\*\*\s*$", lines[i])
                    if pm:
                        if current is not None:
                            positions.append(current)
                        current = {"name": pm.group(1).strip(), "body": []}
                        i += 1
                        continue
                    if current is not None:
                        current["body"].append(lines[i])
                    i += 1
                if current is not None:
                    positions.append(current)
                parts["debates"].append({
                    "id": d_id,
                    "title": d_title,
                    "positions": positions,
                })
            continue

        # Footer (Notes on methodology)
        if line.startswith("## Notes on methodology"):
            footer_lines = lines[i + 1:]
            parts["footer_md"] = "\n".join(footer_lines).strip()
            break

        i += 1

    return parts


def md_to_html(text: str) -> str:
    return markdown.markdown(text, extensions=["tables", "fenced_code"])


def render_entry_title(title_raw: str) -> str:
    """Split entry title into main + CN subtitle + tag pill."""
    # Pattern: "Main title · CN title [FACT|OPINION]"
    tag_match = re.search(r"\[(FACT|OPINION)\]\s*$", title_raw)
    tag_html = ""
    title_clean = title_raw
    if tag_match:
        tag_kind = tag_match.group(1)
        tag_class = "fact" if tag_kind == "FACT" else "opinion"
        tag_html = f' <span class="tag {tag_class}">{tag_kind}</span>'
        title_clean = title_raw[:tag_match.start()].strip()

    if "·" in title_clean:
        parts = title_clean.split("·", 1)
        main = parts[0].strip()
        cn = parts[1].strip()
        return f'<span>{main}</span> <span class="cn-title">· {cn}</span>{tag_html}'
    return f"<span>{title_clean}</span>{tag_html}"


def render_entry_body(body_md: str) -> str:
    """Convert entry body markdown, splitting Source line."""
    lines = body_md.split("\n")
    source_line = ""
    body_lines = []
    for ln in lines:
        if ln.startswith("Source:"):
            source_line = ln[len("Source:"):].strip()
        else:
            body_lines.append(ln)
    body_md_clean = "\n".join(body_lines).strip()
    body_html = md_to_html(body_md_clean)
    if source_line:
        # Inline-md the source line so links render
        src_html = md_to_html(source_line).replace("<p>", "").replace("</p>", "")
        body_html += f'<p class="source"><strong>Source:</strong> {src_html}</p>'
    return body_html


def render_position(pos: dict) -> str:
    body_text = "\n".join(pos["body"]).strip()
    body_html = md_to_html(body_text)
    return (
        f'<div class="position">'
        f'<h4>{pos["name"]}</h4>'
        f"{body_html}"
        f"</div>"
    )


def linkify_reading_paths(html: str) -> str:
    """Convert bare entry IDs like '1.1 files-over-prompts' into anchor links.

    Matches patterns: '1.1', '5.2', 'D1' followed by text. Links to #entry-1.1 or
    #debate-D1 respectively.
    """
    def repl_entry(m: re.Match) -> str:
        eid = m.group(1)
        rest = m.group(2)
        return f'<a href="#entry-{eid}">{eid} {rest}</a>'

    def repl_debate(m: re.Match) -> str:
        did = m.group(1)
        rest = m.group(2)
        return f'<a href="#debate-{did}">{did} {rest}</a>'

    # Entry ID pattern: N.N followed by space + label text up to · or end-of-segment
    # Label must start with a letter (any case) or '/' (for "/agents" etc)
    html = re.sub(
        r"(\d\.\d)\s+([A-Za-z/][A-Za-z0-9 \-/]*?)(?=\s*[·\n<]|$)",
        repl_entry,
        html,
    )
    # Debate ID pattern: D<digit> followed by space + label
    html = re.sub(
        r"(D\d)\s+([A-Za-z/][A-Za-z0-9 \-/]*?)(?=\s*[·\n<]|$)",
        repl_debate,
        html,
    )
    return html


def build(md_path: Path, out_path: Path) -> None:
    md_text = md_path.read_text(encoding="utf-8")
    parts = parse_landscape(md_text)

    # Header
    header_html = md_to_html(parts["header_block"])

    # Reading paths (with anchor-linked entry IDs)
    rp_html = linkify_reading_paths(md_to_html(parts["reading_paths_md"]))

    # Clusters
    clusters_html_parts = []
    for cluster in parts["clusters"]:
        intro_html = md_to_html(cluster["intro_md"])
        entries_html_parts = []
        for entry in cluster["entries"]:
            title_html = render_entry_title(entry["title"])
            body_html = render_entry_body(entry["body_md"])
            entries_html_parts.append(
                f'<details class="entry" id="entry-{entry["id"]}">'
                f"<summary>{entry['id']} {title_html}</summary>"
                f'<div class="body">{body_html}</div>'
                f"</details>"
            )
        entries_html = "\n".join(entries_html_parts)
        clusters_html_parts.append(
            f'<section class="cluster" id="cluster-{cluster["num"]}">'
            f"<h2>{cluster['num']}. {cluster['title']}</h2>"
            f'<div class="cluster-intro">{intro_html}</div>'
            f"{entries_html}"
            f"</section>"
        )
    clusters_html = "\n".join(clusters_html_parts)

    # Debates
    debates_html_parts = []
    for debate in parts["debates"]:
        positions_html = "\n".join(render_position(p) for p in debate["positions"])
        debates_html_parts.append(
            f'<details class="debate" id="debate-{debate["id"]}">'
            f'<summary>{debate["id"]}. {debate["title"]}</summary>'
            f'<div class="positions">{positions_html}</div>'
            f"</details>"
        )
    debates_html = "\n".join(debates_html_parts)

    # Footer
    footer_html = md_to_html(parts["footer_md"])

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{parts["title"]}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header>
<h1>{parts["title"]}</h1>
{header_html}
</header>

<div class="toolbar">
<button id="btn-expand">Expand all</button>
<button id="btn-collapse">Collapse all</button>
</div>

<section class="reading-paths">
<h2 style="margin-top:0;border-top:none;padding-top:0">Reading paths</h2>
{rp_html}
</section>

{clusters_html}

<section id="active-debates">
<h2>Active Debates · 活跃争论</h2>
{debates_html}
</section>

<footer>
<h3>Notes on methodology</h3>
{footer_html}
</footer>
</div>

<script>{JS}</script>
</body>
</html>
"""
    out_path.write_text(html, encoding="utf-8")


def main() -> int:
    md_path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "landscape.md"
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "landscape.html"
    build(md_path, out_path)
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
