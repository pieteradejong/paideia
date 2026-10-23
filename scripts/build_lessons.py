#!/usr/bin/env python3
"""data/curated/lessons.yaml -> web/data/lessons.json

Two rules the course cannot be allowed to break:
  - every question has exactly one correct option
  - every option, right or wrong, explains itself

The second is the pedagogical one. A quiz that tells you only that you were
wrong teaches less than no quiz, because it costs attention and returns nothing.
"""

from __future__ import annotations

from common import BuildError, check_questions, check_reading, load_yaml, report, run, write_json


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

            words = check_reading(where, lesson["reading"])
            lesson["words"] = words
            total_words += words

            check_questions(where, lesson["questions"])
            total_questions += len(lesson["questions"])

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
