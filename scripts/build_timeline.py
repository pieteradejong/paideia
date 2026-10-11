#!/usr/bin/env python3
"""data/curated/timeline.yaml -> web/data/timeline.json

Checks, all of which stop the build:
  - no entry uses year 0 (there is no year 0; -1 is 1 BC and 1 is AD 1)
  - every span ends on or after it starts
  - every work points at a person id that exists
  - every entry falls inside meta.range
  - ids are unique across the whole file
  - certainty is one of the four permitted values
"""

from __future__ import annotations

from common import BuildError, load_yaml, report, run, write_json

CERTAINTY = {"attested", "conventional", "traditional", "disputed"}
LANES = {"politics", "war", "society", "philosophy", "literature", "history", "science"}


def check_year(value, where: str, lo: int, hi: int) -> None:
    if value is None:
        return
    if not isinstance(value, int):
        raise BuildError(f"{where}: year {value!r} is not an integer")
    if value == 0:
        raise BuildError(f"{where}: year 0 does not exist (use -1 for 1 BC, 1 for AD 1)")
    if not lo <= value <= hi:
        raise BuildError(f"{where}: year {value} is outside meta.range [{lo}, {hi}]")


def main() -> None:
    src = load_yaml("timeline.yaml")
    lo, hi = src["meta"]["range"]
    seen: dict[str, str] = {}

    def claim(entry_id: str, where: str) -> None:
        if entry_id in seen:
            raise BuildError(f"{where}: duplicate id {entry_id!r} (also in {seen[entry_id]})")
        seen[entry_id] = where

    people = {}
    for person in src["people"]:
        where = f"people/{person['id']}"
        claim(person["id"], where)
        check_year(person["start"], where, lo, hi)
        check_year(person["end"], where, lo, hi)
        if person["end"] < person["start"]:
            raise BuildError(f"{where}: ends ({person['end']}) before it starts ({person['start']})")
        if person["certainty"] not in CERTAINTY:
            raise BuildError(f"{where}: unknown certainty {person['certainty']!r}")
        if person["lane"] not in LANES:
            raise BuildError(f"{where}: unknown lane {person['lane']!r}")
        people[person["id"]] = person

    for era in src["eras"]:
        where = f"eras/{era['id']}"
        claim(era["id"], where)
        check_year(era["start"], where, lo, hi)
        check_year(era["end"], where, lo, hi)
        if era["end"] < era["start"]:
            raise BuildError(f"{where}: ends before it starts")
        if era["certainty"] not in CERTAINTY:
            raise BuildError(f"{where}: unknown certainty {era['certainty']!r}")

    for event in src["events"]:
        where = f"events/{event['id']}"
        claim(event["id"], where)
        check_year(event["start"], where, lo, hi)
        check_year(event.get("end"), where, lo, hi)
        if event.get("end") is not None and event["end"] < event["start"]:
            raise BuildError(f"{where}: ends before it starts")
        if event["certainty"] not in CERTAINTY:
            raise BuildError(f"{where}: unknown certainty {event['certainty']!r}")

    for work in src["works"]:
        where = f"works/{work['id']}"
        claim(work["id"], where)
        start, end = work["composed"]
        check_year(start, where, lo, hi)
        check_year(end, where, lo, hi)
        if end < start:
            raise BuildError(f"{where}: composed range ends before it starts")
        if work["author"] not in people:
            raise BuildError(f"{where}: author {work['author']!r} is not a person in this file")
        # Denormalise the author's name so the view need not join.
        work["author_name"] = people[work["author"]]["name"]

    path = write_json("timeline.json", src)
    report(
        path,
        eras=len(src["eras"]),
        people=len(src["people"]),
        events=len(src["events"]),
        works=len(src["works"]),
    )


if __name__ == "__main__":
    run(main)
