#!/usr/bin/env python3
"""Convert Markdown files to styled HTML with a blue color scheme."""

import sys
import re
import os
from pathlib import Path


CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }

body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    font-size: 16px;
    line-height: 1.75;
    background: #e8f0fe;
    color: #1a2b4a;
    padding: 40px 20px;
}

.container {
    max-width: 900px;
    margin: 0 auto;
    background: #ffffff;
    border-radius: 12px;
    box-shadow: 0 4px 24px rgba(30, 80, 180, 0.12);
    padding: 48px 56px;
}

h1, h2, h3, h4, h5, h6 {
    color: #1a56b0;
    font-weight: 700;
    line-height: 1.3;
    margin-top: 1.6em;
    margin-bottom: 0.6em;
}

h1 {
    font-size: 2em;
    border-bottom: 3px solid #1a56b0;
    padding-bottom: 10px;
    color: #0d3d8c;
}

h2 {
    font-size: 1.5em;
    border-bottom: 1.5px solid #bad4f5;
    padding-bottom: 6px;
    color: #1a56b0;
}

h3 { font-size: 1.2em; color: #2370c8; }
h4 { font-size: 1.05em; color: #3a85d8; }

p { margin: 0.75em 0; }

a { color: #1a73e8; text-decoration: none; }
a:hover { text-decoration: underline; color: #0d3d8c; }

ul, ol {
    margin: 0.75em 0 0.75em 1.8em;
}

li { margin: 0.3em 0; }

blockquote {
    border-left: 4px solid #4a90d9;
    background: #eef5ff;
    margin: 1.2em 0;
    padding: 12px 20px;
    border-radius: 0 8px 8px 0;
    color: #2c4f8a;
}

blockquote p { margin: 0; }

code {
    background: #ddeaff;
    color: #0d3d8c;
    padding: 2px 6px;
    border-radius: 4px;
    font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
    font-size: 0.88em;
}

pre {
    background: #0d2a5e;
    color: #c8dcff;
    padding: 20px 24px;
    border-radius: 8px;
    overflow-x: auto;
    margin: 1.2em 0;
    line-height: 1.6;
    font-size: 0.9em;
}

pre code {
    background: transparent;
    color: inherit;
    padding: 0;
    border-radius: 0;
    font-size: inherit;
}

table {
    width: 100%;
    border-collapse: collapse;
    margin: 1.2em 0;
    font-size: 0.95em;
}

thead tr {
    background: #1a56b0;
    color: #ffffff;
}

th, td {
    padding: 10px 16px;
    text-align: left;
    border: 1px solid #bad4f5;
}

tbody tr:nth-child(even) { background: #eef5ff; }
tbody tr:hover { background: #ddeaff; }

hr {
    border: none;
    border-top: 2px solid #bad4f5;
    margin: 2em 0;
}

img {
    max-width: 100%;
    border-radius: 8px;
    box-shadow: 0 2px 12px rgba(30, 80, 180, 0.15);
    margin: 0.5em 0;
}

.toc {
    background: #eef5ff;
    border: 1px solid #bad4f5;
    border-radius: 8px;
    padding: 20px 28px;
    margin: 1.5em 0 2em;
    display: inline-block;
    min-width: 260px;
}

.toc-title {
    font-weight: 700;
    color: #1a56b0;
    margin-bottom: 10px;
    font-size: 1em;
}

.toc ul { margin: 0; padding-left: 1.2em; }
.toc li { margin: 4px 0; }
.toc a { color: #2370c8; font-size: 0.92em; }
"""


def escape_html(text):
    return (text
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;"))


def inline(text):
    """Process inline markdown: bold, italic, code, links, images."""
    # Inline code FIRST — protect its contents from further processing
    code_spans = []
    def save_code(m):
        idx = len(code_spans)
        code_spans.append(f'<code>{escape_html(m.group(1))}</code>')
        return f'\x00CODE{idx}\x00'
    text = re.sub(r'`([^`]+)`', save_code, text)

    # Images before links
    text = re.sub(
        r'!\[([^\]]*)\]\(([^)]+)\)',
        lambda m: f'<img src="{m.group(2)}" alt="{escape_html(m.group(1))}">',
        text
    )
    # Links
    text = re.sub(
        r'\[([^\]]+)\]\(([^)]+)\)',
        lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>',
        text
    )
    # Bold
    text = re.sub(r'\*\*(\S.*?\S|\S)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'__(\S.*?\S|\S)__', r'<strong>\1</strong>', text)
    # Italic — * version: no adjacent *
    text = re.sub(r'(?<!\*)\*(\S[^*]*?\S|\S)\*(?!\*)', r'<em>\1</em>', text)
    # Italic — _ version: require non-word boundary so foo_bar_baz is not affected
    text = re.sub(r'(?<!\w)_(\S[^_]*?\S|\S)_(?!\w)', r'<em>\1</em>', text)

    # Restore code spans
    for i, code in enumerate(code_spans):
        text = text.replace(f'\x00CODE{i}\x00', code)
    return text


def md_to_html(md_text):
    lines = md_text.splitlines()
    html_parts = []
    toc_entries = []
    i = 0
    in_list = None   # 'ul' or 'ol'
    in_code = False
    code_lang = ""
    code_lines = []

    def close_list():
        nonlocal in_list
        if in_list:
            html_parts.append(f"</{in_list}>")
            in_list = None

    slug_counter = {}

    def make_slug(text):
        raw = re.sub(r'<[^>]+>', '', text).strip().lower()
        raw = re.sub(r'[^\w一-鿿\- ]+', '', raw)
        slug = re.sub(r'[\s]+', '-', raw).strip('-')
        slug_counter[slug] = slug_counter.get(slug, 0) + 1
        if slug_counter[slug] > 1:
            slug = f"{slug}-{slug_counter[slug] - 1}"
        return slug

    while i < len(lines):
        line = lines[i]

        # Fenced code block
        if line.startswith("```"):
            if not in_code:
                close_list()
                in_code = True
                code_lang = line[3:].strip()
                code_lines = []
            else:
                in_code = False
                lang_class = f' class="language-{code_lang}"' if code_lang else ""
                code_content = escape_html("\n".join(code_lines))
                html_parts.append(f'<pre><code{lang_class}>{code_content}</code></pre>')
            i += 1
            continue

        if in_code:
            code_lines.append(line)
            i += 1
            continue

        # Headings
        m = re.match(r'^(#{1,6})\s+(.*)', line)
        if m:
            close_list()
            level = len(m.group(1))
            text = inline(escape_html(m.group(2)))
            slug = make_slug(text)
            if level <= 3:
                toc_entries.append((level, text, slug))
            html_parts.append(f'<h{level} id="{slug}">{text}</h{level}>')
            i += 1
            continue

        # Horizontal rule
        if re.match(r'^[-*_]{3,}\s*$', line):
            close_list()
            html_parts.append("<hr>")
            i += 1
            continue

        # Table
        if "|" in line and i + 1 < len(lines) and re.match(r'^[\|\s\-:]+$', lines[i + 1]):
            close_list()
            header_cells = [c.strip() for c in line.strip().strip("|").split("|")]
            i += 2  # skip separator
            rows = []
            while i < len(lines) and "|" in lines[i]:
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            thead = "".join(f"<th>{inline(escape_html(c))}</th>" for c in header_cells)
            tbody = "".join(
                "<tr>" + "".join(f"<td>{inline(escape_html(c))}</td>" for c in row) + "</tr>"
                for row in rows
            )
            html_parts.append(f"<table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table>")
            continue

        # Blockquote
        if line.startswith(">"):
            close_list()
            content = inline(escape_html(line.lstrip(">").strip()))
            html_parts.append(f"<blockquote><p>{content}</p></blockquote>")
            i += 1
            continue

        # Unordered list
        m = re.match(r'^(\s*)[-*+]\s+(.*)', line)
        if m:
            if in_list != "ul":
                close_list()
                in_list = "ul"
                html_parts.append("<ul>")
            html_parts.append(f"<li>{inline(escape_html(m.group(2)))}</li>")
            i += 1
            continue

        # Ordered list
        m = re.match(r'^(\s*)\d+\.\s+(.*)', line)
        if m:
            if in_list != "ol":
                close_list()
                in_list = "ol"
                html_parts.append("<ol>")
            html_parts.append(f"<li>{inline(escape_html(m.group(2)))}</li>")
            i += 1
            continue

        # Empty line
        if line.strip() == "":
            close_list()
            i += 1
            continue

        # Paragraph
        close_list()
        html_parts.append(f"<p>{inline(escape_html(line))}</p>")
        i += 1

    close_list()

    # Build TOC
    toc_html = ""
    if toc_entries:
        toc_items = []
        for level, text, slug in toc_entries:
            indent = "  " * (level - 1)
            toc_items.append(f'{indent}<li><a href="#{slug}">{text}</a></li>')
        toc_html = (
            '<div class="toc">'
            '<div class="toc-title">目录</div>'
            '<ul>' + "\n".join(toc_items) + "</ul>"
            "</div>"
        )

    body = toc_html + "\n".join(html_parts)
    return body


def convert(md_path: Path, out_path: Path):
    md_text = md_path.read_text(encoding="utf-8")
    title = md_path.stem
    body = md_to_html(md_text)

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{escape_html(title)}</title>
<style>
{CSS}
</style>
</head>
<body>
<div class="container">
{body}
</div>
</body>
</html>
"""
    out_path.write_text(html, encoding="utf-8")
    msg = f"  {md_path.name}  ->  {out_path.name}"
    sys.stdout.buffer.write((msg + "\n").encode("utf-8", errors="replace"))


def main():
    args = sys.argv[1:]

    if not args:
        sys.stdout.buffer.write(b"Usage: python md2html.py file1.md file2.md ...\n")
        sys.exit(1)

    targets = [Path(a) for a in args]

    for src in targets:
        src = Path(src)
        if not src.exists():
            print(f"  Not found: {src}")
            continue
        dest = src.with_suffix(".html")
        convert(src, dest)

    print("Done.")


if __name__ == "__main__":
    main()
