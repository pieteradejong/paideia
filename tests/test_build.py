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

    def test_every_page_loads_a_file_the_build_writes(self):
        """Each load("x.json") in web/js has a corresponding built file."""
        wanted = set()
        for source in (WEB / "js").glob("*.js"):
            wanted |= set(re.findall(r'load\(\s*"([^"]+\.json)"', source.read_text(encoding="utf-8")))
            wanted |= set(re.findall(r'"([a-z]+\.json)"\s*\]\.map\(load\)', source.read_text(encoding="utf-8")))
        # home.js builds its list inline; pick those up too.
        home = (WEB / "js" / "home.js").read_text(encoding="utf-8")
        wanted |= set(re.findall(r'"([a-z]+\.json)"', home))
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

    def run_build(self, script: str, yaml_text: str) -> subprocess.CompletedProcess:
        import shutil
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            sandbox = Path(tmp) / "paideia"
            shutil.copytree(ROOT, sandbox, ignore=shutil.ignore_patterns(
                ".git", ".venv", "web", "out", "__pycache__", "data"))
            (sandbox / "data" / "curated").mkdir(parents=True)
            for name in ("timeline.yaml", "readings.yaml", "lessons.yaml"):
                shutil.copy(ROOT / "data" / "curated" / name, sandbox / "data" / "curated" / name)
            target = {"build_timeline.py": "timeline.yaml",
                      "build_readings.py": "readings.yaml",
                      "build_lessons.py": "lessons.yaml"}[script]
            (sandbox / "data" / "curated" / target).write_text(yaml_text, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(sandbox / "scripts" / script)],
                capture_output=True, text=True, cwd=sandbox / "scripts",
            )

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


if __name__ == "__main__":
    unittest.main()
