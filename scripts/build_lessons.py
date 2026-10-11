#!/usr/bin/env python3
"""data/curated/lessons.yaml -> web/data/lessons.json

Two rules the course cannot be allowed to break:
  - every question has exactly one correct option
  - every option, right or wrong, explains itself

The second is the pedagogical one. A quiz that tells you only that you were
wrong teaches less than no quiz, because it costs attention and returns nothing.
"""

from __future__ import annotations

import re

from common import BuildError, load_yaml, report, run, write_json

TYPES = {"choice", "order"}
# Minimal markdown for the reading pane: headings are not used, but **bold**,
# *italic* and `- ` lists are, and the view renders them.
MD_BOLD = re.compile(r"\*\*(.+?)\*\*", re.DOTALL)


def main() -> None:
    src = load_yaml("lessons.yaml")
    seen_lessons = set()
    total_questions = 0
    total_words = 0

    for track in src["tracks"]:
        if not track["lessons"]:
            raise BuildError(f"tracks/{track['id']}: no lessons")

        for lesson in track["lessons"]:
            where = f"{track['id']}/{lesson['id']}"
            if where in seen_lessons:
                raise BuildError(f"duplicate lesson {where}")
            seen_lessons.add(where)

            words = len(lesson["reading"].split())
            if words < 100:
                raise BuildError(f"{where}: reading is {words} words; that is a caption, not a lesson")
            lesson["words"] = words
            total_words += words

            if not lesson["questions"]:
                raise BuildError(f"{where}: no questions")

            for question in lesson["questions"]:
                qwhere = f"{where}#{question['id']}"
                if question["type"] not in TYPES:
                    raise BuildError(f"{qwhere}: unknown question type {question['type']!r}")

                correct = [o for o in question["options"] if o["correct"]]
                if len(correct) != 1:
                    raise BuildError(
                        f"{qwhere}: {len(correct)} correct options; there must be exactly one"
                    )
                for i, option in enumerate(question["options"]):
                    if not str(option.get("why", "")).strip():
                        raise BuildError(
                            f"{qwhere}: option {i + 1} has no explanation -- "
                            "every option must say why it is right or wrong"
                        )
                total_questions += 1

            lesson["question_count"] = len(lesson["questions"])

        track["lesson_count"] = len(track["lessons"])

    path = write_json("lessons.json", src)
    report(
        path,
        tracks=len(src["tracks"]),
        lessons=len(seen_lessons),
        questions=total_questions,
        words=total_words,
    )


if __name__ == "__main__":
    run(main)
