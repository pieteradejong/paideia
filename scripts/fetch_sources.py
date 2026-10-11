#!/usr/bin/env python3
"""Download the third-party datasets into data/raw/ (gitignored).

Nothing in web/ depends on these yet -- the site builds from data/curated/ alone,
so a fresh clone works offline. These are here so the curated chronology and the
hand-entered passages can be checked against canonical sources, and so the atlas
has real coordinates to draw when that view is built out.

    python3 scripts/fetch_sources.py            # fetch anything missing
    python3 scripts/fetch_sources.py --force    # re-download everything
    python3 scripts/fetch_sources.py --list     # show sources and licenses

Each source keeps its own license; see README "Sources" before redistributing
anything derived from them.
"""

from __future__ import annotations

import argparse
import urllib.error
import urllib.request
from pathlib import Path

from common import RAW, run

SOURCES = [
    {
        "id": "pleiades",
        "name": "Pleiades gazetteer of ancient places",
        "url": "https://atlantides.org/downloads/pleiades/dumps/pleiades-places-latest.csv.gz",
        "file": "pleiades-places.csv.gz",
        "license": "CC BY 4.0",
        "why": "~40,000 ancient places with coordinates, for the atlas.",
    },
    {
        "id": "perseus-greek",
        "name": "Perseus canonical Greek literature (catalogue)",
        "url": "https://raw.githubusercontent.com/PerseusDL/canonical-greekLit/master/README.md",
        "file": "perseus-greeklit.md",
        "license": "CC BY-SA 4.0",
        "why": "Entry point for CTS URNs; the full corpus is a git clone, not a file.",
    },
    {
        "id": "perseus-latin",
        "name": "Perseus canonical Latin literature (catalogue)",
        "url": "https://raw.githubusercontent.com/PerseusDL/canonical-latinLit/master/README.md",
        "file": "perseus-latinlit.md",
        "license": "CC BY-SA 4.0",
        "why": "Same, for Latin. Used to verify the passages in readings.yaml.",
    },
]


def fetch(source: dict, force: bool) -> None:
    target = RAW / source["file"]
    if target.exists() and not force:
        print(f"  cached   {source['id']}  ({target.stat().st_size / 1024:.0f} KB)")
        return
    RAW.mkdir(parents=True, exist_ok=True)
    print(f"  fetching {source['id']}  {source['url']}")
    try:
        with urllib.request.urlopen(source["url"], timeout=120) as response:
            target.write_bytes(response.read())
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"  FAILED   {source['id']}: {exc}")
        return
    print(f"  saved    {target.relative_to(RAW.parent.parent)}  ({target.stat().st_size / 1024:.0f} KB)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="re-download even if cached")
    parser.add_argument("--list", action="store_true", help="list sources and exit")
    args = parser.parse_args()

    if args.list:
        for source in SOURCES:
            print(f"{source['id']:16} {source['license']:14} {source['name']}")
            print(f"{'':16} {source['why']}")
            print(f"{'':16} {source['url']}\n")
        return

    for source in SOURCES:
        fetch(source, args.force)


if __name__ == "__main__":
    run(main)
