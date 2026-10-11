#!/usr/bin/env python3
"""data/curated/readings.yaml -> web/data/readings.json

The reader lays original and English side by side, so the two lists must be the
same length -- that is the check this file exists for. It also verifies that
every marginal note points at a line that is actually there, since a note
attached to line 9 of an eight-line poem silently disappears in the view.
"""

from __future__ import annotations

from common import BuildError, load_yaml, report, run, write_json

LANGUAGES = {"greek", "latin"}


def main() -> None:
    src = load_yaml("readings.yaml")
    seen = set()
    total_lines = 0
    total_notes = 0

    for passage in src["passages"]:
        where = f"passages/{passage['id']}"
        if passage["id"] in seen:
            raise BuildError(f"{where}: duplicate id")
        seen.add(passage["id"])

        if passage["language"] not in LANGUAGES:
            raise BuildError(f"{where}: unknown language {passage['language']!r}")

        original, english = passage["original"], passage["english"]
        if len(original) != len(english):
            raise BuildError(
                f"{where}: {len(original)} lines of {passage['language']} "
                f"against {len(english)} of English -- they must align"
            )
        if not original:
            raise BuildError(f"{where}: no text")

        for note in passage.get("notes", []):
            if not 1 <= note["line"] <= len(original):
                raise BuildError(
                    f"{where}: note on line {note['line']}, but the passage has "
                    f"{len(original)} lines"
                )

        for entry in passage.get("legacy", []):
            if len(entry) != 3:
                raise BuildError(
                    f"{where}: legacy entries are [original, transliteration, gloss]; "
                    f"got {len(entry)} fields"
                )

        passage["lines"] = len(original)
        total_lines += len(original)
        total_notes += len(passage.get("notes", []))

    path = write_json("readings.json", src)
    report(path, passages=len(src["passages"]), lines=total_lines, notes=total_notes)


if __name__ == "__main__":
    run(main)
