#!/usr/bin/env python3
"""Build the paper PDF from WHITE-PAPER.md using the local Chrome install."""
from __future__ import annotations

import argparse
import html
import os
import re
import subprocess
import tempfile
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "WHITE-PAPER.md"
OUTPUT = ROOT / "cross-fine-tune-adapter-transfer.pdf"

CSS = r"""
@page {
  size: A4;
  margin: 19mm 18mm 20mm 18mm;
}
* { box-sizing: border-box; }
html { color: #1f2937; }
body {
  margin: 0;
  font-family: "Segoe UI", Arial, sans-serif;
  font-size: 10.4pt;
  line-height: 1.55;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}
h1, h2, h3, h4 {
  font-family: "Segoe UI Semibold", "Segoe UI", Arial, sans-serif;
  color: #111111;
  line-height: 1.25;
}
h2 {
  margin: 18pt 0 7pt;
  padding-bottom: 3pt;
  border-bottom: 0.6pt solid #d1d5db;
  font-size: 15pt;
  break-after: avoid;
}
h3 {
  margin: 13pt 0 5pt;
  font-size: 11.5pt;
  break-after: avoid;
}
h4 {
  margin: 12pt 0 5pt;
  font-size: 10.5pt;
  break-after: avoid;
}
p { margin: 0 0 7pt; text-align: justify; }
ul, ol { margin: 0 0 8pt 16pt; padding: 0; }
li { margin: 0 0 3pt; }
strong { color: #111827; }
a { color: #1d4ed8; text-decoration: none; }
hr {
  border: 0;
  border-top: 0.8pt solid #d1d5db;
  margin: 16pt 0;
}
blockquote {
  margin: 8pt 0 10pt;
  padding: 6pt 10pt;
  border-left: 2pt solid #9ca3af;
  background: #f9fafb;
  color: #333333;
}
code {
  font-family: Consolas, "Courier New", monospace;
  font-size: 9pt;
  background: #f3f4f6;
  padding: 1pt 3pt;
  border-radius: 2pt;
}
pre {
  margin: 8pt 0 12pt;
  padding: 9pt 11pt;
  background: #f8fafc;
  border: 0.7pt solid #e5e7eb;
  border-radius: 3pt;
  white-space: pre-wrap;
  word-wrap: break-word;
  break-inside: avoid;
}
pre code { background: transparent; padding: 0; font-size: 8.5pt; }
table {
  width: 100%;
  margin: 6pt 0 13pt;
  border-collapse: collapse;
  font-family: "Segoe UI", Arial, sans-serif;
  font-size: 8.7pt;
  break-inside: avoid;
}
thead { display: table-header-group; }
th {
  background: #f3f4f6;
  color: #111111;
  font-weight: 600;
  text-align: left;
  padding: 5pt 6pt;
  border: 0.5pt solid #9ca3af;
}
td {
  padding: 4.5pt 6pt;
  border: 0.5pt solid #c7c7c7;
  vertical-align: top;
}
tbody tr:nth-child(even) { background: #fafafa; }
figure {
  margin: 12pt 0 16pt;
  text-align: center;
  break-inside: avoid;
}
figure img {
  max-width: 100%;
  max-height: 185mm;
  object-fit: contain;
}
figcaption {
  margin-top: 5pt;
  font-family: "Segoe UI", Arial, sans-serif;
  font-size: 8.5pt;
  color: #4b5563;
}
.title-block {
  margin: 0 0 16pt;
  padding-bottom: 10pt;
  border-bottom: 1.2pt solid #111111;
  text-align: left;
}
.title-block .label {
  font-size: 8.5pt;
  letter-spacing: 1.2pt;
  text-transform: uppercase;
  color: #555555;
  margin-bottom: 8pt;
}
.title-block h1 {
  margin: 0 0 7pt;
  font-size: 24pt;
}
.title-block .subtitle {
  margin: 0 0 14pt;
  font-size: 12.5pt;
  line-height: 1.35;
  color: #333333;
}
.title-block .meta {
  font-size: 9.5pt;
  line-height: 1.65;
  color: #333333;
}
.title-block .meta strong { color: #111111; }
.appendix { break-before: page; }
"""


def chrome_path() -> Path:
    candidates = [
        os.environ.get("CHROME"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return Path(candidate)
    raise SystemExit("Chrome or Edge not found; set the CHROME environment variable.")


def split_front_matter(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    title = ""
    subtitle = ""
    meta: dict[str, str] = {}
    body_start = 0

    for i, line in enumerate(lines):
        if line.startswith("# ") and not title:
            title = line[2:].strip()
        elif line.startswith("### ") and not subtitle:
            subtitle = line[4:].strip()
        elif line.strip() == "---":
            body_start = i + 1
            break
        else:
            m = re.match(r"\*\*(.+?):\*\*\s*(.+)", line.strip())
            if m:
                meta[m.group(1)] = m.group(2).strip()

    return {"title": title, "subtitle": subtitle, **meta}, "\n".join(lines[body_start:])


def title_block_html(front: dict[str, str]) -> str:
    meta_lines = []
    for key in ("Author", "Date", "Status", "Data"):
        value = front.get(key)
        if value:
            meta_lines.append(
                f"<div><strong>{html.escape(key)}:</strong> {html.escape(value)}</div>"
            )

    subtitle = (
        f'<div class="subtitle">{html.escape(front.get("subtitle", ""))}</div>'
        if front.get("subtitle")
        else ""
    )
    return (
        '<section class="title-block">'
        '<div class="label">White Paper</div>'
        f'<h1>{html.escape(front.get("title", "Paper"))}</h1>'
        f"{subtitle}"
        f'<div class="meta">{"".join(meta_lines)}</div>'
        "</section>"
    )


def images_to_figures(body: str) -> str:
    pattern = re.compile(
        r'<p>\s*<img alt="([^"]*)" src="([^"]*)"\s*/?>\s*</p>', re.IGNORECASE
    )

    def repl(match: re.Match[str]) -> str:
        alt, src = match.group(1), match.group(2)
        caption = f"<figcaption>{html.escape(alt)}</figcaption>" if alt else ""
        return (
            f'<figure><img alt="{html.escape(alt)}" src="{html.escape(src)}">'
            f"{caption}</figure>"
        )

    return pattern.sub(repl, body)


def hide_empty_table_headers(body: str) -> str:
    def repl(match: re.Match[str]) -> str:
        table = match.group(0)
        thead = re.search(r"<thead>.*?</thead>", table, re.DOTALL)
        if not thead:
            return table
        cells = re.findall(r"<th[^>]*>(.*?)</th>", thead.group(0), re.DOTALL)
        if cells and all(not re.sub(r"<[^>]+>", "", cell).strip() for cell in cells):
            return table.replace(thead.group(0), "")
        return table

    return re.sub(r"<table>.*?</table>", repl, body, flags=re.DOTALL)


def mark_appendix(body: str) -> str:
    return re.sub(r"<h2>(Appendix\b[^<]*)</h2>", r'<h2 class="appendix">\1</h2>', body)


def build_html() -> str:
    text = SOURCE.read_text(encoding="utf-8")
    front, body_md = split_front_matter(text)
    body = markdown.markdown(
        body_md,
        extensions=["tables", "fenced_code", "sane_lists", "toc"],
        output_format="html5",
    )
    body = images_to_figures(body)
    body = hide_empty_table_headers(body)
    body = mark_appendix(body)
    base = ROOT.as_uri().rstrip("/") + "/"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(front.get("title", "Cross-Fine-Tune Adapter Transfer"))}</title>
<meta name="author" content="{html.escape(front.get("Author", "Patryk Gumny"))}">
<meta name="description" content="{html.escape(front.get("subtitle", ""))}">
<base href="{base}">
<style>{CSS}</style>
</head>
<body>
{title_block_html(front)}
{body}
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUTPUT, help="output PDF path")
    args = parser.parse_args()
    output = args.out.resolve()

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="paper-pdf-") as tmp:
        tmp_dir = Path(tmp)
        html_path = tmp_dir / "paper.html"
        pdf_path = tmp_dir / "paper.pdf"
        profile = tmp_dir / "chrome-profile"
        html_path.write_text(build_html(), encoding="utf-8")

        command = [
            str(chrome_path()),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-first-run",
            "--allow-file-access-from-files",
            "--no-pdf-header-footer",
            f"--user-data-dir={profile}",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=180)
        if result.returncode != 0 or not pdf_path.exists():
            print(result.stdout)
            print(result.stderr)
            raise SystemExit(f"PDF generation failed (exit {result.returncode})")

        try:
            output.write_bytes(pdf_path.read_bytes())
        except PermissionError as exc:
            raise SystemExit(
                f"cannot write {output}: close the PDF viewer and run again"
            ) from exc

    size_kb = output.stat().st_size / 1024
    print(f"wrote {output} ({size_kb:.0f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
