#!/usr/bin/env python3
"""Download the curriculum's public-domain texts into data/raw/texts/ (gitignored).

Reads data/curated/curriculum.yaml -- the same file docs/curriculum.md is built
from, so the reading list and the download list cannot drift apart -- and saves
each `download` under the file name docs/curriculum.md gives it.

Every download declares text it `expect`s to find near the top of the file. A
file that does not contain it is deleted and reported: a wrong catalogue number
fails here, loudly, instead of leaving the wrong book on disk.

    python3 scripts/fetch_texts.py                # fetch anything missing
    python3 scripts/fetch_texts.py --force        # re-download everything
    python3 scripts/fetch_texts.py --list         # show what would be fetched
    python3 scripts/fetch_texts.py --check-links  # check every URL answers; download nothing

Polite by construction: one request at a time, a pause between requests, and a
plain client name with nothing personal in it. Exit 1 if anything failed.
"""

from __future__ import annotations

import argparse
import time
import urllib.error
import urllib.request

from build_curriculum import all_readings, downloads, validate
from common import RAW, load_yaml, run

TEXTS = RAW / "texts"
USER_AGENT = "paideia-curriculum-fetch/1.0"
PAUSE = 2.0          # seconds between requests to the same mirrors
HEAD_BYTES = 20_000  # how far into a file `expect` must appear


def request(url: str, method: str = "GET") -> urllib.request.Request:
    return urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT})


def fetch(entry: dict, name: str, force: bool) -> bool:
    target = TEXTS / name
    if target.exists() and not force:
        print(f"  cached   {name}  ({target.stat().st_size / 1024:.0f} KB)")
        return True
    dl = entry["download"]
    try:
        with urllib.request.urlopen(request(dl["url"]), timeout=120) as response:
            body = response.read()
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"  FAILED   {name}: {dl['url']}: {exc}")
        return False
    head = body[:HEAD_BYTES].decode("utf-8", errors="replace").lower()
    if dl["expect"].lower() not in head:
        print(f"  WRONG    {name}: {dl['url']} does not mention {dl['expect']!r} near the top -- "
              "check the catalogue number")
        return False
    TEXTS.mkdir(parents=True, exist_ok=True)
    target.write_bytes(body)
    print(f"  saved    {name}  ({len(body) / 1024:.0f} KB)")
    return True


def check_link(url: str) -> str | None:
    """None if the URL answers 2xx/3xx; otherwise the reason. Falls back to GET
    because some servers refuse HEAD."""
    for method in ("HEAD", "GET"):
        try:
            with urllib.request.urlopen(request(url, method), timeout=60) as response:
                if response.status < 400:
                    return None
        except urllib.error.HTTPError as exc:
            reason = f"HTTP {exc.code}"
            if method == "HEAD" and exc.code in (403, 405, 501):
                continue
            return reason
        except (urllib.error.URLError, TimeoutError) as exc:
            return str(exc)
    return "no answer"


def every_url(src: dict) -> list[tuple[str, str]]:
    urls = []
    for reading in all_readings(src):
        young = reading.get("young") or {}
        for entry in reading.get("pd", []) + young.get("pd", []):
            urls.append((reading["id"], entry["url"]))
            if entry.get("download"):
                urls.append((reading["id"], entry["download"]["url"]))
    return list(dict.fromkeys(urls))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="re-download even if present")
    parser.add_argument("--list", action="store_true", help="list downloads and exit")
    parser.add_argument("--check-links", action="store_true", help="check every URL, download nothing")
    args = parser.parse_args()

    src = load_yaml("curriculum.yaml")
    validate(src)  # never act on a curriculum the build would refuse
    pending = [(entry, name) for reading in all_readings(src) for entry, name in downloads(reading)]

    if args.list:
        for entry, name in pending:
            print(f"{name:34} {entry['download']['url']}")
        print(f"\n{len(pending)} files")
        return

    failures = 0
    if args.check_links:
        urls = every_url(src)
        for i, (rid, url) in enumerate(urls):
            problem = check_link(url)
            if problem:
                failures += 1
                print(f"  BROKEN   {rid}: {url}: {problem}")
            if i + 1 < len(urls):
                time.sleep(PAUSE / 2)
        print(f"\n{len(urls) - failures} of {len(urls)} links answer")
    else:
        for i, (entry, name) in enumerate(pending):
            cached = (TEXTS / name).exists() and not args.force
            if not fetch(entry, name, args.force):
                failures += 1
            if not cached and i + 1 < len(pending):
                time.sleep(PAUSE)
        print(f"\n{len(pending) - failures} of {len(pending)} texts in {TEXTS.relative_to(RAW.parent.parent)}/")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    run(main)
