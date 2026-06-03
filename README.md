# md2html

A zero-dependency Python script that converts Markdown files into styled HTML with a clean blue color scheme.

## Features

- **Blue theme** — light blue background, dark blue headings, navy code blocks
- **Auto-generated TOC** — clickable table of contents built from headings (H1–H3)
- **Full Markdown support** — headings, bold, italic, inline code, fenced code blocks, tables, blockquotes, ordered/unordered lists, links, images, horizontal rules
- **Safe inline parsing** — inline code is protected first, so underscores inside identifiers like `sys_id` or `SNPG_INTERNAL` never trigger italic rendering
- **No dependencies** — standard library only (`re`, `pathlib`, `sys`)

## Usage

```bash
python md2html.py file1.md file2.md ...
```

Each input file produces a sibling `.html` file in the same directory.

**Example:**

```bash
python md2html.py README.md notes.md report.md
# README.html, notes.html, report.html are created
```

## Output Style

| Element | Style |
|---------|-------|
| Page background | `#e8f0fe` (light blue) |
| Card | White, rounded, soft shadow |
| H1 | `#0d3d8c`, bottom border |
| H2 | `#1a56b0`, subtle border |
| Inline code | Light blue background, dark blue text |
| Code blocks | Dark navy (`#0d2a5e`) background |
| Tables | Blue header row, alternating row highlight |
| Blockquotes | Left blue border, light blue fill |

## Requirements

- Python 3.6+

## License

MIT
