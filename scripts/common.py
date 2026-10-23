"""Shared plumbing for the build scripts.

Every build_*.py reads YAML out of data/curated/, validates it, and writes JSON
into web/data/. Validation failures raise BuildError and stop the build, which
is deliberate: the site is published by CI straight from a build, so a build
that refuses to emit is the only thing standing between a typo and the web.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CURATED = ROOT / "data" / "curated"
RAW = ROOT / "data" / "raw"
WEB = ROOT / "web"
OUT = WEB / "data"


class BuildError(Exception):
    """A curated file said something that cannot be true."""


def load_yaml(name: str) -> dict:
    path = CURATED / name
    if not path.exists():
        raise BuildError(f"missing curated source: {path.relative_to(ROOT)}")
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def write_json(name: str, payload: object) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    with path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))
    return path


def report(path: Path, **counts: int) -> None:
    size = path.stat().st_size
    detail = ", ".join(f"{v} {k}" for k, v in counts.items())
    print(f"  {path.relative_to(ROOT)}  {size / 1024:.0f} KB  ({detail})")


QUESTION_TYPES = {"choice", "order"}


def check_reading(where: str, text: str, minimum: int = 100) -> int:
    """A lesson reading long enough to teach something. Returns its word count."""
    words = len(str(text).split())
    if words < minimum:
        raise BuildError(f"{where}: reading is {words} words; that is a caption, not a lesson")
    return words


def check_questions(where: str, questions: list) -> None:
    """The two rules every checked question in the site obeys, in Learn and Language alike:
    exactly one correct option, and every option -- right or wrong -- explains itself."""
    if not questions:
        raise BuildError(f"{where}: no questions")
    seen = set()
    for question in questions:
        qwhere = f"{where}#{question['id']}"
        if question["id"] in seen:
            raise BuildError(f"{qwhere}: duplicate question id")
        seen.add(question["id"])
        if question["type"] not in QUESTION_TYPES:
            raise BuildError(f"{qwhere}: unknown question type {question['type']!r}")
        correct = [o for o in question["options"] if o["correct"]]
        if len(correct) != 1:
            raise BuildError(f"{qwhere}: {len(correct)} correct options; there must be exactly one")
        for i, option in enumerate(question["options"]):
            if not str(option.get("why", "")).strip():
                raise BuildError(
                    f"{qwhere}: option {i + 1} has no explanation -- "
                    "every option must say why it is right or wrong"
                )


def run(main) -> None:
    """Wrap a build step so a BuildError prints cleanly instead of a traceback."""
    try:
        main()
    except BuildError as exc:
        print(f"\n  BUILD FAILED: {exc}\n", file=sys.stderr)
        raise SystemExit(1)
