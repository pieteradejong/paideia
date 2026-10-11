#!/usr/bin/env python3
"""essays/*.md -> web/essays/*.html (+ optional print PDF in out/)

Markdown in, two outputs. The web build is always run; the PDF build needs
WeasyPrint, which needs native libraries (`brew install pango cairo gdk-pixbuf
libffi`), so it is opt-in with --pdf and says so plainly if it cannot run.

Front matter is YAML and must carry at least a title, a deck and an issue
number. The issue number orders the index; it is not derived from the filename,
so essays can be renamed without renumbering.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import markdown
import yaml

from common import ROOT, WEB, BuildError, report, run, write_json

ESSAYS = ROOT / "essays"
OUT_HTML = WEB / "essays"
OUT_PDF = ROOT / "out"

FRONT_MATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
TAGS = re.compile(r"<[^>]+>")
REQUIRED = ("title", "deck", "issue", "date")

PAGE = """<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} — Paideia</title>
<link rel="stylesheet" href="../css/site.css">
<script type="module" src="../js/shell.js"></script>
<main class="prose">
  <article>
    <p class="eyebrow">Essay {issue} · {date}</p>
    <h1>{title}</h1>
    <p class="deck">{deck}</p>
    {body}
    <footer class="colophon">
      <p>{author} · <a href="../essays.html">All essays</a></p>
    </footer>
  </article>
</main>
"""


def parse(path: Path) -> tuple[dict, str]:
    raw = path.read_text(encoding="utf-8")
    match = FRONT_MATTER.match(raw)
    if not match:
        raise BuildError(f"{path.name}: missing YAML front matter")
    meta = yaml.safe_load(match.group(1)) or {}
    for key in REQUIRED:
        if key not in meta:
            raise BuildError(f"{path.name}: front matter needs `{key}`")
    return meta, raw[match.end():]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", action="store_true", help="also render print PDFs (needs WeasyPrint)")
    args = parser.parse_args()

    sources = sorted(ESSAYS.glob("*.md"))
    if not sources:
        raise BuildError("no essays in essays/")

    OUT_HTML.mkdir(parents=True, exist_ok=True)
    md = markdown.Markdown(extensions=["extra", "smarty"])
    index = []

    for path in sources:
        meta, body = parse(path)
        md.reset()
        html = md.convert(body)
        slug = path.stem
        (OUT_HTML / f"{slug}.html").write_text(
            PAGE.format(
                title=meta["title"],
                deck=meta["deck"].strip(),
                issue=meta["issue"],
                date=meta["date"],
                author=meta.get("author", ""),
                body=html,
            ),
            encoding="utf-8",
        )
        words = len(TAGS.sub(" ", html).split())
        index.append(
            {
                "slug": slug,
                "title": meta["title"],
                "deck": meta["deck"].strip(),
                "issue": meta["issue"],
                "date": str(meta["date"]),
                "tags": meta.get("tags", []),
                "words": words,
                "minutes": max(1, round(words / 220)),
            }
        )

    index.sort(key=lambda e: e["issue"], reverse=True)
    path = write_json("essays.json", {"essays": index})
    report(path, essays=len(index), words=sum(e["words"] for e in index))

    if args.pdf:
        try:
            from weasyprint import HTML  # noqa: PLC0415
        except (ImportError, OSError) as exc:
            print(
                f"  PDF skipped: WeasyPrint unavailable ({exc.__class__.__name__}).\n"
                "  macOS needs: brew install pango cairo gdk-pixbuf libffi",
                file=sys.stderr,
            )
            return
        OUT_PDF.mkdir(exist_ok=True)
        for entry in index:
            source = OUT_HTML / f"{entry['slug']}.html"
            HTML(filename=str(source), base_url=str(WEB)).write_pdf(
                OUT_PDF / f"{entry['slug']}.pdf"
            )
        print(f"  out/  {len(index)} PDFs")


if __name__ == "__main__":
    run(main)
