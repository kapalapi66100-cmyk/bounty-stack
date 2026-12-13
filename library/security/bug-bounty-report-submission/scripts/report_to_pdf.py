#!/usr/bin/env python3
"""Markdown report -> styled HTML -> A4 PDF (headless Chromium).

Usage:
    python3 report_to_pdf.py report.md [--title "Report title"]

Writes report.html and report.pdf beside the input. No pandoc, wkhtmltopdf or
LaTeX needed: python-markdown for the conversion, Playwright's Chromium for the
print. If Playwright is unavailable the HTML is still written, so the artifact is
never lost.
"""

import asyncio
import pathlib
import sys

CSS = """
body{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;max-width:900px;margin:40px auto;padding:0 24px;color:#111;line-height:1.55}
 h1{border-bottom:2px solid #111;padding-bottom:8px}
 h2{margin-top:32px;border-bottom:1px solid #ddd;padding-bottom:4px}
 h3{margin-top:22px}
 code{background:#f3f3f3;padding:1px 4px;border-radius:3px;font-size:13px}
 pre{background:#0d1117;color:#e6edf3;padding:14px;border-radius:6px;overflow:auto;font-size:12px}
 pre code{background:none;color:inherit}
 table{border-collapse:collapse;width:100%;margin:12px 0;font-size:14px}
 th,td{border:1px solid #ddd;padding:7px 9px;text-align:left;vertical-align:top}
 th{background:#f6f8fa}
 blockquote{border-left:3px solid #ccc;margin:12px 0;padding:4px 14px;color:#555}
 @media print{body{margin:0;max-width:none}h2{page-break-after:avoid}pre,table{page-break-inside:avoid}}
"""


def to_html(md_path: pathlib.Path, title: str) -> pathlib.Path:
    text = md_path.read_text(encoding="utf-8")
    try:
        import markdown  # type: ignore

        inner = markdown.markdown(
            text, extensions=["tables", "fenced_code", "sane_lists", "toc"]
        )
    except Exception as exc:  # markdown missing or extension problem
        print(f"[warn] markdown conversion failed ({exc}); writing raw <pre>", file=sys.stderr)
        import html as _html

        inner = f"<pre>{_html.escape(text)}</pre>"

    doc = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{title}</title><style>{CSS}</style></head>"
        f"<body>{inner}</body></html>"
    )
    out = md_path.with_suffix(".html")
    out.write_text(doc, encoding="utf-8")
    return out


async def to_pdf(html_path: pathlib.Path) -> pathlib.Path:
    from playwright.async_api import async_playwright  # type: ignore

    pdf_path = html_path.with_suffix(".pdf")
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page()
        await page.goto(html_path.as_uri(), wait_until="load")
        await page.pdf(
            path=str(pdf_path),
            format="A4",
            print_background=True,
            margin={"top": "18mm", "bottom": "18mm", "left": "16mm", "right": "16mm"},
        )
        await browser.close()
    return pdf_path


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--title")]
    if not args:
        print(__doc__)
        return 1
    md_path = pathlib.Path(args[0]).expanduser().resolve()
    title = md_path.stem
    for i, a in enumerate(argv):
        if a == "--title" and i + 1 < len(argv):
            title = argv[i + 1]

    html_path = to_html(md_path, title)
    print(f"html : {html_path} ({html_path.stat().st_size} bytes)")
    try:
        pdf_path = asyncio.run(to_pdf(html_path))
        data = pdf_path.read_bytes()
        pages = data.count(b"/Type /Page")
        print(f"pdf  : {pdf_path} ({len(data)} bytes, ~{pages} pages)")
    except Exception as exc:
        print(f"[warn] pdf step skipped ({exc}); HTML is ready", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
