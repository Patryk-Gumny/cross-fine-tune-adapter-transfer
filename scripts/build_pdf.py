#!/usr/bin/env python3
"""Build the paper PDF from WHITE-PAPER.md using the local Chrome install."""
from __future__ import annotations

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
  font-family: Georgia, "Times New Roman", serif;
  font-size: 10.5pt;
  line-height: 1.55;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}
h1, h2, h3, h4 {
  font-family: "Segoe UI Semibold", "Segoe UI", Arial, sans-serif;
  color: #111827;
  line-height: 1.2;
}
h2 {
  margin: 20pt 0 8pt;
  padding-bottom: 4pt;
  border-bottom: 1.2pt solid #1f2937;
  font-size: 16pt;
  break-after: avoid;
}
h3 {
  margin: 15pt 0 6pt;
  font-size: 12pt;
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
  margin: 10pt 0 12pt;
  padding: 8pt 12pt;
  border-left: 3pt solid #0f766e;
  background: #f0fdfa;
  color: #134e4a;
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
  background: #111827;
  color: #ffffff;
  font-weight: 600;
  text-align: left;
  padding: 5pt 6pt;
  border: 0.5pt solid #111827;
}
td {
  padding: 4.5pt 6pt;
  border: 0.5pt solid #d1d5db;
  vertical-align: top;
}
tbody tr:nth-child(even) { background: #f9fafb; }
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
.cover {
  min-height: 244mm;
  padding-top: 58mm;
  text-align: left;
  break-after: page;
}
.cover .kicker {
  font-family: "Segoe UI", Arial, sans-serif;
  font-size: 9pt;
  letter-spacing: 1.6pt;
  text-transform: uppercase;
  color: #0f766e;
  margin-bottom: 12pt;
}
.cover h1 {
  max-width: 158mm;
  margin: 0 0 12pt;
  font-size: 30pt;
  letter-spacing: -0.5pt;
}
.cover .subtitle {
  max-width: 156mm;
  margin: 0 0 34pt;
  font-family: "Segoe UI", Arial, sans-serif;
  font-size: 14pt;
  line-height: 1.35;
  color: #374151;
}
.cover .meta {
  font-family: "Segoe UI", Arial, sans-serif;
  font-size: 10.5pt;
  line-height: 1.8;
  color: #374151;
}
.cover .meta strong { color: #111827; }
.cover .rule {
  width: 46mm;
  height: 2pt;
  background: #0f766e;
  margin: 26pt 0;
}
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


def cover_html(front: dict[str, str]) -> str:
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
        '<section class="cover">'
        '<div class="kicker">Preprint &middot; Technical Report</div>'
        f'<h1>{html.escape(front.get("title", "Paper"))}</h1>'
        f"{subtitle}"
        '<div class="rule"></div>'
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
{cover_html(front)}
{body}
</body>
</html>
"""


def main() -> int:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="paper-pdf-") as tmp:
        tmp_dir = Path(tmp)
        html_path = tmp_dir / "paper.html"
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
            f"--print-to-pdf={OUTPUT}",
            html_path.as_uri(),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=180)
        if result.returncode != 0 or not OUTPUT.exists():
            print(result.stdout)
            print(result.stderr)
            raise SystemExit(f"PDF generation failed (exit {result.returncode})")

    size_kb = OUTPUT.stat().st_size / 1024
    print(f"wrote {OUTPUT} ({size_kb:.0f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
