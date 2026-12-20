#!/usr/bin/env python3
"""data/curated/curriculum.yaml -> docs/curriculum.md and web/data/curriculum.json

The curriculum is a reading plan, so the things that can be wrong with it are
the things that make a reading plan useless at the moment you sit down to read:
a link that goes nowhere, an ISBN that names a different book, a reading with no
way to get hold of it, a schedule whose weeks do not add up, a pointer into this
site at a lesson that does not exist. The build refuses all of them.

Week numbers are computed, never written: each stage declares how many reading
hours a week the adult pace assumes, and each reading carries an hour estimate,
so the schedule is the running total. Change an estimate and every later week
moves with it.

Electives are readings outside the schedule: grouped in shelves, validated like
every other reading, but given no week numbers and not counted in a stage.

    python3 scripts/build_curriculum.py          # validate, write docs/curriculum.md + web/data/curriculum.json
    python3 scripts/build_curriculum.py --check  # validate only, write nothing
"""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path

from common import ROOT, BuildError, load_yaml, report, run, write_json

DOC = ROOT / "docs" / "curriculum.md"
ESSAYS = ROOT / "essays"

SOURCES = {
    "perseus": "Perseus",
    "scaife": "Scaife (Perseus)",
    "gutenberg": "Project Gutenberg",
    "standard-ebooks": "Standard Ebooks",
    "latin-library": "The Latin Library",
    "wikisource": "Wikisource",
    "archive": "Internet Archive",
    "lacus-curtius": "LacusCurtius",
    "web": "web",
}
KINDS = {"original", "translation", "retelling", "companion"}
FORMATS = {"txt", "epub", "xml", "html"}
STRAND_IDS = {"language", "logic", "rhetoric", "quadrivium"}
CYCLE_YEARS = {1, 2, 3, 4}
# A stage's reading hours may differ from weeks x hours/week by this much before
# the build calls the declared length a fiction.
TOLERANCE = 0.15
ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def isbn13_ok(isbn: str) -> bool:
    if not re.fullmatch(r"97[89]\d{10}", isbn):
        return False
    digits = [int(c) for c in isbn]
    return sum(d * (1 if i % 2 == 0 else 3) for i, d in enumerate(digits)) % 10 == 0


def site_targets() -> set[str]:
    """Every id in this site a reading may point at, as kind:id."""
    targets = {"language:latin", "language:greek"}
    for track in load_yaml("lessons.yaml")["tracks"]:
        targets.add(f"track:{track['id']}")
        for lesson in track["lessons"]:
            targets.add(f"lesson:{track['id']}/{lesson['id']}")
    for passage in load_yaml("readings.yaml")["passages"]:
        targets.add(f"passage:{passage['id']}")
    for essay in ESSAYS.glob("*.md"):
        targets.add(f"essay:{essay.stem}")
    return targets


def check_pd(where: str, entries: list, modern: bool) -> None:
    for i, pd in enumerate(entries):
        pwhere = f"{where}/pd[{i}]"
        if pd.get("kind") not in KINDS:
            raise BuildError(f"{pwhere}: unknown kind {pd.get('kind')!r} (one of {sorted(KINDS)})")
        if pd.get("source") not in SOURCES:
            raise BuildError(f"{pwhere}: unknown source {pd.get('source')!r}")
        if not str(pd.get("url", "")).startswith("https://"):
            raise BuildError(f"{pwhere}: url must be https://, got {pd.get('url')!r}")
        if pd["kind"] in {"translation", "retelling"} and not pd.get("by"):
            raise BuildError(f"{pwhere}: a {pd['kind']} names who made it (`by`)")
        dl = pd.get("download")
        if dl is None:
            continue
        if modern:
            raise BuildError(
                f"{pwhere}: a download on a reading marked modern -- "
                "a work still in copyright is bought, not fetched"
            )
        if dl.get("format") not in FORMATS:
            raise BuildError(f"{pwhere}: unknown download format {dl.get('format')!r}")
        if not str(dl.get("url", "")).startswith("https://"):
            raise BuildError(f"{pwhere}: download url must be https://")
        if not str(dl.get("expect", "")).strip():
            raise BuildError(
                f"{pwhere}: a download says what text it `expect`s to find, "
                "so a wrong catalogue number is caught when it is fetched"
            )


def check_buy(where: str, entries: list) -> None:
    for i, buy in enumerate(entries):
        bwhere = f"{where}/buy[{i}]"
        for field in ("publisher", "year", "isbn13"):
            if not str(buy.get(field, "")).strip():
                raise BuildError(f"{bwhere}: missing {field}")
        isbn = str(buy["isbn13"]).replace("-", "")
        if not isbn13_ok(isbn):
            raise BuildError(f"{bwhere}: ISBN-13 {buy['isbn13']} fails its checksum")
        buy["isbn13"] = isbn


def check_reading(where: str, reading: dict, seen: set, targets: set) -> None:
    rid = reading.get("id", "")
    if not ID.match(rid):
        raise BuildError(f"{where}: id {rid!r} is not lower-case-with-hyphens")
    if rid in seen:
        raise BuildError(f"{where}: duplicate reading id {rid!r}")
    seen.add(rid)
    for field in ("title", "author", "selection"):
        if not str(reading.get(field, "")).strip():
            raise BuildError(f"{where}/{rid}: missing {field}")
    hours = reading.get("hours")
    if not isinstance(hours, (int, float)) or hours <= 0:
        raise BuildError(f"{where}/{rid}: hours must be a positive number")
    pd, buy = reading.get("pd", []), reading.get("buy", [])
    if not pd and not buy and not reading.get("paideia"):
        raise BuildError(
            f"{where}/{rid}: no materials -- a reading needs a free text (`pd`), "
            "an edition to buy (`buy`) or a page in this site (`paideia`), or nobody can read it"
        )
    modern = bool(reading.get("modern"))
    if modern and not buy:
        raise BuildError(f"{where}/{rid}: marked modern (in copyright) but no edition to buy")
    check_pd(f"{where}/{rid}", pd, modern)
    check_buy(f"{where}/{rid}", buy)
    young = reading.get("young")
    if young is not None:
        if not str(young.get("note", "")).strip():
            raise BuildError(f"{where}/{rid}/young: needs a note saying what a young reader does instead")
        check_pd(f"{where}/{rid}/young", young.get("pd", []), modern=False)
    for ref in reading.get("paideia", []):
        if ref not in targets:
            raise BuildError(f"{where}/{rid}: paideia reference {ref!r} does not exist in this site")


def validate(src: dict) -> dict:
    meta = src["meta"]
    hpw = meta["adult"]["reading_hours_per_week"]
    if not isinstance(hpw, (int, float)) or hpw <= 0:
        raise BuildError("meta/adult/reading_hours_per_week must be a positive number")
    seen: set[str] = set()
    targets = site_targets()
    counts = {"strands": 0, "stages": 0, "units": 0, "readings": 0, "electives": 0}

    strand_ids = set()
    for strand in src["strands"]:
        if strand["id"] not in STRAND_IDS:
            raise BuildError(f"strands/{strand['id']}: unknown strand (one of {sorted(STRAND_IDS)})")
        strand_ids.add(strand["id"])
        for reading in strand["readings"]:
            check_reading(f"strands/{strand['id']}", reading, seen, targets)
            counts["readings"] += 1
        counts["strands"] += 1
    if strand_ids != STRAND_IDS:
        raise BuildError(f"strands: missing {sorted(STRAND_IDS - strand_ids)}")

    stage_ids, years = set(), set()
    for stage in src["stages"]:
        where = f"stages/{stage['id']}"
        if stage["id"] in stage_ids:
            raise BuildError(f"{where}: duplicate stage id")
        stage_ids.add(stage["id"])
        if stage["young"].get("year") not in CYCLE_YEARS:
            raise BuildError(f"{where}: young.year must be a year of the four-year cycle, 1-4")
        years.add(stage["young"]["year"])
        if not str(stage["young"].get("note", "")).strip():
            raise BuildError(f"{where}: young.note says what children read in this stage")
        if not stage["units"]:
            raise BuildError(f"{where}: no units")
        total = 0.0
        for unit in stage["units"]:
            if not unit["readings"]:
                raise BuildError(f"{where}/{unit['id']}: no readings")
            for reading in unit["readings"]:
                check_reading(f"{where}/{unit['id']}", reading, seen, targets)
                total += reading["hours"]
                counts["readings"] += 1
            counts["units"] += 1
        declared = stage["weeks"] * hpw
        if abs(total - declared) > TOLERANCE * declared:
            raise BuildError(
                f"{where}: readings add up to {total:g} hours, but {stage['weeks']} weeks at "
                f"{hpw:g} h/week is {declared:g} -- fix the hours or the weeks"
            )
        stage["hours"] = total
        counts["stages"] += 1
    if years != CYCLE_YEARS:
        raise BuildError(f"stages: no stage covers cycle year(s) {sorted(CYCLE_YEARS - years)}")

    electives = src.get("electives")
    if electives is not None:
        if not str(electives.get("blurb", "")).strip():
            raise BuildError("electives: needs a blurb saying what the shelves are for")
        shelf_ids = set()
        for shelf in electives.get("shelves", []):
            where = f"electives/{shelf.get('id')}"
            if not ID.match(str(shelf.get("id", ""))) or shelf["id"] in shelf_ids:
                raise BuildError(f"{where}: shelf id missing, malformed or duplicated")
            shelf_ids.add(shelf["id"])
            if not str(shelf.get("title", "")).strip() or not shelf.get("readings"):
                raise BuildError(f"{where}: a shelf needs a title and at least one reading")
            for reading in shelf["readings"]:
                check_reading(where, reading, seen, targets)
                counts["electives"] += 1
        if not shelf_ids:
            raise BuildError("electives: no shelves")
    return counts


# -- rendering ----------------------------------------------------------------

def link(pd: dict) -> str:
    if pd["source"] == "web":
        return f"[{pd.get('by') or pd['url']}]({pd['url']})"
    label = SOURCES[pd["source"]]
    who = f", {pd['by']}" if pd.get("by") else ""
    return f"[{label}{who}]({pd['url']})"


def downloads(reading: dict) -> list[tuple[dict, str]]:
    """Every (pd entry, file name) a reading downloads, young-learner texts included.
    The one place file names are made: fetch_texts.py imports this."""
    out = [(p, f"{reading['id']}-{i}.{p['download']['format']}")
           for i, p in enumerate(reading.get("pd", [])) if p.get("download")]
    young = reading.get("young") or {}
    out += [(p, f"{reading['id']}-young-{i}.{p['download']['format']}")
            for i, p in enumerate(young.get("pd", [])) if p.get("download")]
    return out


def elective_readings(src: dict) -> list[dict]:
    return [r for sh in (src.get("electives") or {}).get("shelves", []) for r in sh["readings"]]


def all_readings(src: dict) -> list[dict]:
    every = [r for s in src["strands"] for r in s["readings"]]
    every += [r for st in src["stages"] for u in st["units"] for r in u["readings"]]
    return every + elective_readings(src)


def materials(reading: dict) -> list[str]:
    lines = []
    originals = [p for p in reading.get("pd", []) if p["kind"] == "original"]
    others = [p for p in reading.get("pd", []) if p["kind"] != "original"]
    if originals:
        lines.append("  - Original: " + " · ".join(link(p) for p in originals))
    if others:
        lines.append("  - Free: " + " · ".join(link(p) for p in others))
    for buy in reading.get("buy", []):
        title = f"*{buy['title']}*, " if buy.get("title") else ""
        by = f"{buy['by']}, " if buy.get("by") else ""
        note = f" — {buy['note']}" if buy.get("note") else ""
        lines.append(f"  - Buy: {title}{by}{buy['publisher']} {buy['year']}, ISBN {buy['isbn13']}{note}")
    files = [f"`data/raw/texts/{name}`" for _, name in downloads(reading)]
    if files:
        lines.append("  - On disk after `make texts`: " + ", ".join(files))
    young = reading.get("young")
    if young:
        extra = (" " + " · ".join(link(p) for p in young.get("pd", []))) if young.get("pd") else ""
        lines.append(f"  - Young learners: {young['note'].strip()}{extra}")
    if reading.get("paideia"):
        lines.append("  - In this site: " + ", ".join(f"`{r}`" for r in reading["paideia"]))
    return lines


def reading_block(reading: dict, prefix: str = "") -> list[str]:
    head = f"- {prefix}**{reading['author']}, *{reading['title']}*** — {reading['selection']} ({reading['hours']:g} h)"
    out = [head]
    if reading.get("why"):
        out.append(f"  {reading['why'].strip()}")
    return out + materials(reading)


def weeks_label(start_h: float, end_h: float, hpw: float, offset: int) -> str:
    first = offset + int(start_h // hpw) + 1
    last = offset + max(first - offset, math.ceil(end_h / hpw))
    return f"Week {first}" if first == last else f"Weeks {first}–{last}"


def render(src: dict, counts: dict) -> str:
    meta = src["meta"]
    hpw = meta["adult"]["reading_hours_per_week"]
    out = [
        "# Curriculum",
        "",
        "<!-- Generated by scripts/build_curriculum.py from data/curated/curriculum.yaml. "
        "Edit the YAML, then `make curriculum`; do not edit this file. -->",
        "",
        meta["intro"].strip(),
        "",
        f"{counts['readings']} readings in {counts['stages']} stages and {counts['strands']} strands"
        + (f", and {counts['electives']} electives outside the schedule. " if counts["electives"] else ". ") +
        "Every reading has a free public-domain text, an edition to buy, or a page in "
        "this site; `make texts` downloads the free texts into `data/raw/texts/`.",
        "",
        "## Two paces",
        "",
        meta["paces"].strip(),
        "",
        "| Stage | Adult: weeks | Adult: reading hours | Young learners: cycle year |",
        "|---|---|---|---|",
    ]
    for stage in src["stages"]:
        young = stage["young"]
        out.append(f"| {stage['title']} | {stage['weeks']} | {stage['hours']:g} | {young['year']} |")
    total_weeks = sum(s["weeks"] for s in src["stages"])
    out += [
        "",
        f"Adult total: {total_weeks} weeks of reading at {hpw:g} hours a week, about "
        f"{total_weeks / meta['adult']['weeks_per_year']:.1f} years at "
        f"{meta['adult']['weeks_per_year']} weeks a year, with the strands alongside.",
        "",
        "## Editorial position",
        "",
        meta["position"].strip(),
        "",
        "## The strands",
        "",
        "These run alongside the stages for the whole course, at their own pace.",
        "",
    ]
    for strand in src["strands"]:
        out += [f"### {strand['title']}", "", strand["blurb"].strip(), ""]
        for reading in strand["readings"]:
            out += reading_block(reading)
        out.append("")

    offset = 0
    for stage in src["stages"]:
        young = stage["young"]
        out += [f"## {stage['title']}", "", stage["blurb"].strip(), "",
                f"*Adult pace: {stage['weeks']} weeks. Young learners: year {young['year']} of the "
                f"cycle. {young['note'].strip()}*", ""]
        elapsed = 0.0
        for unit in stage["units"]:
            out += [f"### {unit['title']}", ""]
            if unit.get("blurb"):
                out += [unit["blurb"].strip(), ""]
            for reading in unit["readings"]:
                label = weeks_label(elapsed, elapsed + reading["hours"], hpw, offset)
                out += reading_block(reading, prefix=f"{label}: ")
                elapsed += reading["hours"]
            out.append("")
        offset += stage["weeks"]

    electives = src.get("electives")
    if electives:
        out += ["## Electives", "", electives["blurb"].strip(), ""]
        for shelf in electives["shelves"]:
            out += [f"### {shelf['title']}", ""]
            if shelf.get("blurb"):
                out += [shelf["blurb"].strip(), ""]
            for reading in shelf["readings"]:
                out += reading_block(reading)
            out.append("")

    out += ["## Shopping list", "",
            "Every edition named above, once each, in course order.", ""]
    seen = set()
    for reading in all_readings(src):
        for buy in reading.get("buy", []):
            if buy["isbn13"] in seen:
                continue
            seen.add(buy["isbn13"])
            title = buy.get("title") or reading["title"]
            by = f", {buy['by']}" if buy.get("by") else ""
            out.append(f"- {reading['author']}, *{title}*{by} — {buy['publisher']} {buy['year']}, "
                       f"ISBN {buy['isbn13']}")
    out.append("")
    return "\n".join(out)


# -- the site's Curriculum tab -------------------------------------------------

def reading_json(reading: dict, when: str | None = None) -> dict:
    """What curriculum.js shows for a reading: the same facts as the markdown, with
    links already labelled and the download plumbing left out."""
    out = {k: reading[k] for k in ("id", "author", "title", "selection", "hours")}
    if when:
        out["when"] = when
    if reading.get("why"):
        out["why"] = reading["why"].strip()
    if reading.get("modern"):
        out["modern"] = True
    out["free"] = [{"label": SOURCES[p["source"]] if p["source"] != "web" else (p.get("by") or "web"),
                    "by": p.get("by") if p["source"] != "web" else None,
                    "kind": p["kind"], "url": p["url"]} for p in reading.get("pd", [])]
    out["buy"] = [{k: b[k] for k in ("title", "by", "publisher", "year", "isbn13", "note") if b.get(k)}
                  for b in reading.get("buy", [])]
    if reading.get("young"):
        out["young"] = reading["young"]["note"].strip()
    out["site"] = list(reading.get("paideia", []))
    return out


def site_json(src: dict, counts: dict) -> dict:
    meta = src["meta"]
    hpw = meta["adult"]["reading_hours_per_week"]
    stages, offset = [], 0
    for stage in src["stages"]:
        elapsed, units = 0.0, []
        for unit in stage["units"]:
            readings = []
            for reading in unit["readings"]:
                readings.append(reading_json(reading, weeks_label(elapsed, elapsed + reading["hours"], hpw, offset)))
                elapsed += reading["hours"]
            units.append({"id": unit["id"], "title": unit["title"], "readings": readings})
        stages.append({"id": stage["id"], "title": stage["title"], "blurb": stage["blurb"].strip(),
                       "weeks": stage["weeks"], "hours": stage["hours"],
                       "young_year": stage["young"]["year"], "young": stage["young"]["note"].strip(),
                       "units": units})
        offset += stage["weeks"]
    electives = src.get("electives") or {}
    return {
        "intro": meta["intro"].strip(),
        "position": meta["position"].strip(),
        "hours_per_week": hpw,
        "weeks_per_year": meta["adult"]["weeks_per_year"],
        "total_weeks": offset,
        "counts": counts,
        "strands": [{"id": s["id"], "title": s["title"], "blurb": s["blurb"].strip(),
                     "readings": [reading_json(r) for r in s["readings"]]} for s in src["strands"]],
        "stages": stages,
        "electives": {"blurb": str(electives.get("blurb", "")).strip(),
                      "shelves": [{"id": sh["id"], "title": sh["title"],
                                   "blurb": str(sh.get("blurb", "")).strip(),
                                   "readings": [reading_json(r) for r in sh["readings"]]}
                                  for sh in electives.get("shelves", [])]},
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="validate only")
    args = parser.parse_args()
    src = load_yaml("curriculum.yaml")
    counts = validate(src)
    if args.check:
        print(f"  curriculum.yaml valid ({counts['readings']} readings)")
        return
    DOC.write_text(render(src, counts), encoding="utf-8")
    size = DOC.stat().st_size
    detail = ", ".join(f"{v} {k}" for k, v in counts.items())
    print(f"  {DOC.relative_to(ROOT)}  {size / 1024:.0f} KB  ({detail})")
    report(write_json("curriculum.json", site_json(src, counts)), **counts)


if __name__ == "__main__":
    run(main)
