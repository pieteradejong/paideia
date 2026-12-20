"""Contract tests: what the views assume, asserted against what the build emits.

There is no DOM here. These tests exist to catch the failure this architecture is
actually prone to -- a build script and a view drifting apart, so the page loads,
fetches its JSON, and silently renders nothing. Run `make test`.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
DATA = WEB / "data"


def build_once() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_all.py")],
        capture_output=True, text=True, cwd=ROOT / "scripts",
    )
    if result.returncode:
        raise AssertionError(f"build failed:\n{result.stdout}\n{result.stderr}")


class BuildProduces(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        build_once()
        cls.timeline = json.loads((DATA / "timeline.json").read_text(encoding="utf-8"))
        cls.lessons = json.loads((DATA / "lessons.json").read_text(encoding="utf-8"))
        cls.readings = json.loads((DATA / "readings.json").read_text(encoding="utf-8"))
        cls.essays = json.loads((DATA / "essays.json").read_text(encoding="utf-8"))
        cls.language = {
            lang: json.loads((DATA / f"language-{lang}.json").read_text(encoding="utf-8"))
            for lang in ("latin", "greek")
        }

    def test_every_page_loads_a_file_the_build_writes(self):
        """Each load("x.json") in web/js has a corresponding built file."""
        wanted = set()
        for source in (WEB / "js").glob("*.js"):
            wanted |= set(re.findall(r'load\(\s*"([^"]+\.json)"', source.read_text(encoding="utf-8")))
            wanted |= set(re.findall(r'"([a-z-]+\.json)"\s*\]\.map\(load\)', source.read_text(encoding="utf-8")))
        # home.js builds its list inline; pick those up too.
        home = (WEB / "js" / "home.js").read_text(encoding="utf-8")
        wanted |= set(re.findall(r'"([a-z-]+\.json)"', home))
        self.assertTrue(wanted, "no JSON loads found -- the regex has drifted")
        for name in sorted(wanted):
            self.assertTrue((DATA / name).exists(), f"web/js loads data/{name}, which the build does not write")

    def test_every_html_page_references_files_that_exist(self):
        for page in WEB.glob("*.html"):
            html = page.read_text(encoding="utf-8")
            for ref in re.findall(r'(?:href|src)="([^"]+)"', html):
                if ref.startswith(("http", "#", "data:")):
                    continue
                self.assertTrue((page.parent / ref).exists(), f"{page.name} references missing {ref}")

    # -- timeline contract -------------------------------------------------
    def test_timeline_works_carry_a_denormalised_author_name(self):
        """timeline.js prints work.author_name directly; it must be present."""
        for work in self.timeline["works"]:
            self.assertIn("author_name", work, f"{work['id']} has no author_name")

    def test_no_year_zero_anywhere(self):
        years = []
        for era in self.timeline["eras"]:
            years += [era["start"], era["end"]]
        for person in self.timeline["people"]:
            years += [person["start"], person["end"]]
        for event in self.timeline["events"]:
            years += [event["start"], event.get("end")]
        for work in self.timeline["works"]:
            years += work["composed"]
        self.assertNotIn(0, [y for y in years if y is not None])

    def test_every_timeline_lane_has_a_band_in_the_view(self):
        """A lane with no matching band in timeline.js would be invisible."""
        view = (WEB / "js" / "timeline.js").read_text(encoding="utf-8")
        bands = set(re.findall(r'lanes:\s*\["([a-z]+)"\]', view))
        lanes = {p["lane"] for p in self.timeline["people"]} | {e["lane"] for e in self.timeline["events"]}
        self.assertEqual(lanes - bands, set(), "lanes in the data with no band in timeline.js")

    # -- lessons contract --------------------------------------------------
    def test_lessons_expose_the_counts_the_rail_prints(self):
        for track in self.lessons["tracks"]:
            self.assertIn("lesson_count", track)
            for lesson in track["lessons"]:
                self.assertIn("question_count", lesson)
                self.assertIn("words", lesson)

    def test_storage_key_is_versioned(self):
        """learn.js keys localStorage off this; bumping it must be deliberate."""
        self.assertRegex(self.lessons["meta"]["storage_key"], r"\.v\d+$")

    def test_each_question_has_one_answer_and_every_option_explains_itself(self):
        for track in self.lessons["tracks"]:
            for lesson in track["lessons"]:
                for question in lesson["questions"]:
                    correct = [o for o in question["options"] if o["correct"]]
                    self.assertEqual(len(correct), 1, f"{lesson['id']}#{question['id']}")
                    for option in question["options"]:
                        self.assertTrue(option["why"].strip(), f"{lesson['id']}#{question['id']}")

    # -- readings contract -------------------------------------------------
    def test_parallel_text_aligns(self):
        for passage in self.readings["passages"]:
            self.assertEqual(
                len(passage["original"]), len(passage["english"]),
                f"{passage['id']}: original and English are different lengths",
            )
            self.assertEqual(passage["lines"], len(passage["original"]))

    def test_reader_rail_can_group_every_passage(self):
        """reader.js groups by language into exactly two lists."""
        for passage in self.readings["passages"]:
            self.assertIn(passage["language"], {"greek", "latin"})

    def test_every_passage_cites_a_canonical_urn(self):
        for passage in self.readings["passages"]:
            self.assertRegex(passage["perseus"], r"^urn:cts:(greek|latin)Lit:")

    # -- language contract -------------------------------------------------
    def test_language_storage_key_is_versioned_and_shared(self):
        keys = {course["meta"]["storage_key"] for course in self.language.values()}
        self.assertEqual(len(keys), 1, "language.js reads the key from latin.json only")
        self.assertRegex(keys.pop(), r"\.v\d+$")

    def test_every_generated_drill_explains_itself(self):
        for lang, course in self.language.items():
            for unit in course["units"]:
                for drill in unit["drills"]:
                    self.assertTrue(drill["answer"].strip(), f"{lang}/{drill['id']}")
                    self.assertIn(drill["answer"], drill["why"], f"{lang}/{drill['id']}: why must show the form")

    def test_every_language_question_has_one_answer_and_explains_itself(self):
        for lang, course in self.language.items():
            sets = [course["phonology"]["practice_drills"]]
            for unit in course["units"]:
                sets += [unit["questions"], unit["stress_drills"]]
            for questions in sets:
                for question in questions:
                    self.assertEqual(sum(o["correct"] for o in question["options"]), 1, f"{lang}#{question['id']}")
                    for option in question["options"]:
                        self.assertTrue(option["why"].strip(), f"{lang}#{question['id']}")

    def test_unit_references_resolve(self):
        """language.js looks paradigms and words up by id; a dangling id renders nothing."""
        for lang, course in self.language.items():
            for unit in course["units"]:
                for pid in unit.get("paradigms", []):
                    self.assertIn(pid, course["paradigms"], f"{lang}/{unit['id']}")
                for wid in unit["vocab"]:
                    self.assertIn(wid, course["vocab"], f"{lang}/{unit['id']}")
                    self.assertIn("headword", course["vocab"][wid])

    def test_latin_words_carry_syllables_and_stress(self):
        for word in self.language["latin"]["vocab"].values():
            self.assertEqual("".join(word["syllables"]), word["lemma"])
            self.assertLess(word["stress"], len(word["syllables"]))

    def test_graded_readings_align(self):
        for lang, course in self.language.items():
            for unit in course["units"]:
                reading = unit.get("graded_reading")
                if reading:
                    self.assertEqual(len(reading["original"]), len(reading["english"]), f"{lang}/{unit['id']}")

    # -- essays contract ---------------------------------------------------
    def test_every_indexed_essay_was_rendered(self):
        for essay in self.essays["essays"]:
            self.assertTrue(
                (WEB / "essays" / f"{essay['slug']}.html").exists(),
                f"{essay['slug']} is in the index but was not rendered",
            )

    def test_essays_are_ordered_newest_first(self):
        issues = [e["issue"] for e in self.essays["essays"]]
        self.assertEqual(issues, sorted(issues, reverse=True))


class BuildRefuses(unittest.TestCase):
    """The validators are the test suite for the curated files. Prove they bite."""

    def run_build(self, script: str, yaml_text: str | dict[str, str]) -> subprocess.CompletedProcess:
        """Run one build step in a copy of the repo with curated files replaced.
        `yaml_text` is the new text of the step's own file, or {path under data/curated: text}."""
        import shutil
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            sandbox = Path(tmp) / "paideia"
            shutil.copytree(ROOT, sandbox, ignore=shutil.ignore_patterns(
                ".git", ".venv", "web", "out", "__pycache__", "data"))
            shutil.copytree(ROOT / "data" / "curated", sandbox / "data" / "curated")
            if isinstance(yaml_text, str):
                target = {"build_timeline.py": "timeline.yaml",
                          "build_readings.py": "readings.yaml",
                          "build_lessons.py": "lessons.yaml",
                          "build_curriculum.py": "curriculum.yaml"}[script]
                yaml_text = {target: yaml_text}
            for name, text in yaml_text.items():
                (sandbox / "data" / "curated" / name).write_text(text, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(sandbox / "scripts" / script)],
                capture_output=True, text=True, cwd=sandbox / "scripts",
            )

    def curated(self, name: str) -> str:
        return (ROOT / "data" / "curated" / name).read_text(encoding="utf-8")

    def refuse_language(self, files: dict[str, str], message: str) -> None:
        result = self.run_build("build_language.py", files)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(message, result.stderr)

    def test_year_zero_is_rejected(self):
        src = (ROOT / "data" / "curated" / "timeline.yaml").read_text(encoding="utf-8")
        broken = src.replace("start: -1200\n    end: -1150", "start: 0\n    end: -1150", 1)
        result = self.run_build("build_timeline.py", broken)
        self.assertEqual(result.returncode, 1)
        self.assertIn("year 0", result.stderr)

    def test_misaligned_parallel_text_is_rejected(self):
        src = (ROOT / "data" / "curated" / "readings.yaml").read_text(encoding="utf-8")
        broken = src.replace(
            '      - "A life without examination is not a life a human being can live."',
            '      - "A life without examination is not a life a human being can live."\n      - "Extra line."',
            1,
        )
        result = self.run_build("build_readings.py", broken)
        self.assertEqual(result.returncode, 1)
        self.assertIn("must align", result.stderr)

    def test_an_option_with_no_explanation_is_rejected(self):
        src = (ROOT / "data" / "curated" / "lessons.yaml").read_text(encoding="utf-8")
        broken = re.sub(r'^(\s+)why: ".*"$', r'\1why: ""', src, count=1, flags=re.MULTILINE)
        result = self.run_build("build_lessons.py", broken)
        self.assertEqual(result.returncode, 1)
        self.assertIn("no explanation", result.stderr)

    # -- language validators ----------------------------------------------
    LATIN = "language/latin/"
    GREEK = "language/greek/"

    def test_an_empty_paradigm_cell_is_rejected(self):
        name = self.LATIN + "paradigms.yaml"
        broken = self.curated(name).replace("accusative: [puellam, puellās]", "accusative: [puellam, null]", 1)
        self.refuse_language({name: broken}, "empty cell with no stated reason")

    def test_a_latin_look_alike_letter_is_rejected(self):
        name = self.LATIN + "vocab.yaml"
        broken = self.curated(name).replace("lemma: puella", "lemma: puell\u0430", 1)  # Cyrillic a
        self.refuse_language({name: broken}, "not Latin letters and macrons only")

    def test_a_greek_form_that_is_not_nfc_is_rejected(self):
        import unicodedata
        name = self.GREEK + "vocab.yaml"
        broken = self.curated(name).replace("genitive: τιμῆς", "genitive: " + unicodedata.normalize("NFD", "τιμῆς"), 1)
        self.refuse_language({name: broken}, "not NFC-normalised")

    def test_a_wrong_latin_stress_is_rejected(self):
        name = self.LATIN + "vocab.yaml"
        broken = self.curated(name).replace("stress_position: antepenult", "stress_position: penult", 1)
        self.refuse_language({name: broken}, "declared stress")

    def test_a_greek_accent_against_the_rules_is_rejected(self):
        name = self.GREEK + "vocab.yaml"
        broken = self.curated(name).replace("lemma: γνώμη", "lemma: γνῶμη", 1)
        self.refuse_language({name: broken}, "circumflex on the penult, but the ultima is long")

    def test_a_word_used_before_it_is_taught_is_rejected(self):
        units, vocab = self.LATIN + "units.yaml", self.LATIN + "vocab.yaml"
        src = self.curated(units)
        u00 = src[src.index("  - id: u00"):src.index("  - id: u01")]
        later = src + "\n" + u00.replace("id: u00", "id: u02", 1)
        moved = self.curated(vocab).replace("    unit: u01\n    derivatives: []", "    unit: u02\n    derivatives: []", 1)
        self.refuse_language({units: later, vocab: moved}, "first taught in u02")

    def test_a_misaligned_graded_reading_is_rejected(self):
        name = self.LATIN + "units.yaml"
        broken = self.curated(name).replace(
            '        - "Rome is in Italy."', '        - "Rome is in Italy."\n        - "Extra line."', 1)
        self.refuse_language({name: broken}, "must align")

    # -- curriculum validator -----------------------------------------------
    def refuse_curriculum(self, broken: str, message: str) -> None:
        self.assertNotEqual(broken, self.curated("curriculum.yaml"), "the test's edit did not apply")
        result = self.run_build("build_curriculum.py", broken)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(message, result.stderr)

    def test_a_duplicate_reading_id_is_rejected(self):
        src = self.curated("curriculum.yaml")
        self.refuse_curriculum(src.replace("- id: gr-odyssey", "- id: gr-iliad", 1), "duplicate reading id")

    def test_an_isbn_with_a_bad_checksum_is_rejected(self):
        src = self.curated("curriculum.yaml")
        self.refuse_curriculum(src.replace('isbn13: "9780226470498"', 'isbn13: "9780226470499"', 1),
                               "fails its checksum")

    def test_a_reading_with_no_materials_is_rejected(self):
        src = self.curated("curriculum.yaml")
        start = src.index("          - id: gr-poetics")
        block = src[start:src.index("\n\n", start)]
        bare = block[:block.index("            pd:")]
        self.refuse_curriculum(src.replace(block, bare.rstrip(), 1), "no materials")

    def test_a_dangling_site_reference_is_rejected(self):
        src = self.curated("curriculum.yaml")
        self.refuse_curriculum(src.replace('"passage:iliad-1-1"', '"passage:iliad-24-1"', 1),
                               "does not exist in this site")

    def test_a_download_of_an_in_copyright_work_is_rejected(self):
        src = self.curated("curriculum.yaml")
        broken = src.replace(
            "        modern: true\n        paideia: [\"language:latin\"]\n",
            "        modern: true\n        paideia: [\"language:latin\"]\n        pd:\n"
            "          - kind: original\n            source: web\n            url: https://example.org/llpsi\n"
            "            download: {url: \"https://example.org/llpsi.txt\", format: txt, expect: \"Familia\"}\n", 1)
        self.refuse_curriculum(broken, "bought, not fetched")

    def test_a_download_without_an_expect_is_rejected(self):
        src = self.curated("curriculum.yaml")
        self.refuse_curriculum(src.replace(', format: txt, expect: "Categories"}', ", format: txt}", 1),
                               "`expect`")

    def test_an_elective_reusing_a_scheduled_id_is_rejected(self):
        src = self.curated("curriculum.yaml")
        self.assertIn("\nelectives:\n", src, "curriculum.yaml has no electives section")
        start = src.index("\nelectives:\n")
        first = src.index("      - id: ", src.index("readings:", start))
        line_end = src.index("\n", first)
        broken = src[:first] + "      - id: gr-iliad" + src[line_end:]
        self.refuse_curriculum(broken, "duplicate reading id")

    def test_an_elective_shelf_with_no_readings_is_rejected(self):
        src = self.curated("curriculum.yaml")
        start = src.index("\nelectives:\n")
        cut = src.index("    readings:", start)
        self.refuse_curriculum(src[:cut] + "    readings: []\n", "at least one reading")

    def test_hours_that_do_not_fit_the_weeks_are_rejected(self):
        src = self.curated("curriculum.yaml")
        self.refuse_curriculum(src.replace("    weeks: 28\n", "    weeks: 40\n", 1), "fix the hours or the weeks")


class CurriculumPage(unittest.TestCase):
    """curriculum.js reads these fields; the build must write them."""

    def test_the_tab_gets_weeks_counts_and_materials(self):
        build_once()
        data = json.loads((DATA / "curriculum.json").read_text(encoding="utf-8"))
        for key in ("intro", "position", "total_weeks", "hours_per_week", "counts", "strands", "stages", "electives"):
            self.assertIn(key, data)
        scheduled = [r for st in data["stages"] for u in st["units"] for r in u["readings"]]
        self.assertEqual(len(scheduled) + sum(len(s["readings"]) for s in data["strands"]), data["counts"]["readings"])
        self.assertTrue(all(r["when"].startswith("Week") for r in scheduled))
        shelved = [r for sh in data["electives"]["shelves"] for r in sh["readings"]]
        self.assertEqual(len(shelved), data["counts"]["electives"])
        self.assertTrue(all("when" not in r for r in shelved), "electives have no week numbers")
        for r in scheduled + shelved:
            self.assertTrue(r["free"] or r["buy"] or r["site"], f"{r['id']} shows no materials")
            for f in r["free"]:
                self.assertTrue(f["url"].startswith("https://"), r["id"])

    def test_the_tab_is_in_the_header(self):
        self.assertIn('"curriculum.html"', (WEB / "js" / "shell.js").read_text(encoding="utf-8"))


class CurriculumDoc(unittest.TestCase):
    """docs/curriculum.md is generated and committed; it must be what the YAML builds."""

    def test_curriculum_md_is_up_to_date(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import build_curriculum
            from common import load_yaml
        finally:
            sys.path.pop(0)
        src = load_yaml("curriculum.yaml")
        expected = build_curriculum.render(src, build_curriculum.validate(src))
        actual = (ROOT / "docs" / "curriculum.md").read_text(encoding="utf-8")
        self.assertEqual(actual, expected, "docs/curriculum.md is stale: run `make curriculum`")


if __name__ == "__main__":
    unittest.main()
