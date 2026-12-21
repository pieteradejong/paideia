# Changelog

All notable changes to this project. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Removed

- The GitHub Pages workflow (`pages.yml`): Vercel serves the site instead (`docs/DECISIONS.md` #11).

### Fixed
- Vercel build: the build packages go into a throwaway venv; Vercel's uv-managed `python3` refused a system-wide `pip install` (PEP 668), which failed the first preview build.
- Language tab: the course and pane in the URL hash are matched against the known keys, not trusted; `#constructor` and other inherited names no longer crash the page (CodeQL js/xss alerts 1 and 2).

- Phones: the home page no longer scrolls sideways (the cards grid sized itself to two 250 px
  columns on a 375 px screen); no text is under 12 px (labels, counts and the tagline were 10-11 px);
  form fields are 16 px so iOS does not zoom on focus; header tabs and the theme toggle are 44 px tall
  on touch screens. Mobile audit: 21 FAIL → 0 across seven pages and six devices.

- CI is green again (red since 2026-10-27): `configure-pages` failed because Pages is off while the
  repo is private. The Pages steps and the deploy job now run only on a public repo; every run
  still builds and tests, now through `./init.sh` and `./test.sh --ci` on `ubuntu-24.04` (D108).

### Changed

- `.python-version` pins 3.15 for tools that read it, matching CI and `init.sh` (`docs/DECISIONS.md` #7).

- CI is `.github/workflows/ci.yml`: a `tests` job (`./init.sh`, `./test.sh --ci`) that Vercel's Deployment
  Checks wait for, and a `live` job after each production deploy (`docs/DECISIONS.md` #11).

- Python 3.14 → 3.15, locally (`init.sh` prefers `python3.15`) and in CI (`pages.yml`). Homebrew had
  removed 3.14, leaving `.venv/` broken; the pinned packages are unchanged and the build output, tests
  and essay PDF all pass on 3.15.2 (`docs/DECISIONS.md` #7).

- `./test.sh` gains six steps: `pins` (requirements pinned with `==` and installed at that
  version; third-party actions pinned by SHA), `js` (every view module syntax-checked by Node),
  `links` (every local script, stylesheet and module import a page loads exists; relative links
  in the docs resolve), `reproducible` (a second build is byte-identical to the first), and
  `gate` (the workspace security gate; `--ci` skips it). `secrets` also refuses tracked build
  output or raw data, and `python` now requires the Python version CI uses (3.15 since #7), not ≥ 3.11.

- Dependencies: PyYAML 6.0.3, Jinja2 3.1.6, WeasyPrint 70.0. Markdown 3.7 → 3.10.3, held
  below 3.11 until that line settles (`docs/DECISIONS.md` #6). The build output is unchanged.

### Added

- **Curriculum tab** (`curriculum.html`): the reading plan as a page in the site, with jump links to
  each stage, the strands and the editorial position, and a filter that narrows every section to the
  readings that match. `build_curriculum.py` now also writes `web/data/curriculum.json`; the home page
  has a Curriculum card.
- Curriculum `electives`: shelves of readings outside the schedule, validated like every other reading
  but with no week numbers (`scripts/build_curriculum.py`). 27 electives on four shelves (science,
  philosophy, literature, Asia), and Ptolemy's *Almagest*, Archimedes and Newton's *Principia* in the
  quadrivium strand: 30 works from a great-books shelf photograph that the plan did not yet cover. The
  95-week schedule is unchanged (`docs/DECISIONS.md` #12).
- Deploys to Vercel (`vercel.json`, `scripts/vercel-build.sh`) at `paideia-padj.vercel.app`, with
  security headers; every page carries `<meta name="build-commit">` for the CI `live` check. `./test.sh`
  gains a `deploy-build` step, and its `shell` step now lints `scripts/*.sh` too (`docs/DECISIONS.md` #11).

- **Curriculum** (`docs/curriculum.md`): a staged classical-education reading plan, 75 readings in six
  stages (Foundations, Greece, Rome, late antiquity and the Middle Ages, Renaissance and early modern,
  the modern world) and four strands (Latin and Greek, logic, rhetoric, the quadrivium), at an adult pace
  (6 reading hours a week; week numbers computed from hour estimates) and a young-learner pace (a
  four-year cycle taken three times, with public-domain retellings for ages 6-9). Every reading names a
  free text (Project Gutenberg, Perseus/Scaife, Wikisource, LacusCurtius), a modern edition to buy with a
  verified ISBN-13, or both. Generated from `data/curated/curriculum.yaml` by `scripts/build_curriculum.py`
  (`make curriculum`, also run by `make data`), which refuses bad ISBNs, readings with no materials,
  dangling site references and schedules that do not add up (`docs/DECISIONS.md` #8, #9).
- `make texts` (`scripts/fetch_texts.py`): downloads the curriculum's public-domain texts into
  `data/raw/texts/` (gitignored), checking each file names the work it should; `--check-links` checks
  every URL, and `./test.sh --fetch` runs it as the `text-links` step (`docs/DECISIONS.md` #10).

- **Language tab** (`language.html`): Classical Latin and Attic Greek in parallel, units 0–1
  of each. Sounds under two (Latin) or three (Greek) pronunciation systems in IPA; grammar
  readings with explained questions; paradigm tables; typed drills generated from every table
  cell; stress and accent questions generated from the vocabulary; spaced review in five
  Leitner boxes; graded readings that use only words already taught. Greek can be typed with
  Latin letters (Beta Code marks), and accent mistakes can be forgiven. An adult /
  young-learner switch changes the pace and shows chants (`docs/DECISIONS.md` #3–#5).
- `scripts/build_language.py` and its validators: script and NFC checks, principal parts,
  the Latin penult rule, the Greek accent rules, no word used before it is taught, aligned
  graded readings. 13 new tests.
- `docs/language-course.md`: who the course is for, the unit sequence and how to add a unit.
- `init.sh`, `test.sh` and `run.sh` at the root: `init.sh` creates or reuses `.venv/` with the
  pinned dependencies; `test.sh` runs every check as named steps (Python and pip check, no tracked
  `.env`, shell syntax and shellcheck, compile, `make data`, `make test`; `--fetch` adds the
  dataset download, `--quick` skips the build) and prints a summary; `run.sh` wraps the Makefile
  targets and `run.sh test` delegates to `test.sh` (dotfiles D35).
- Repository: first commit of the site, validators, tests and workflows as a private GitHub
  repo (`docs/DECISIONS.md` #1).
- `.github/workflows/security.yml`: the workspace's reusable security workflow (gitleaks plus
  the gate) on every push and pull request.
- `docs/DECISIONS.md`, `docs/worklog.md` and this changelog.

### Known

- The `Build and deploy` workflow fails at `actions/configure-pages`: the GitHub plan does not
  allow Pages on a private repo (HTTP 422 when enabling it). Build and tests pass before that
  step. It stays red until the repo is public or the workflow is split (`docs/DECISIONS.md` #2,
  `docs/worklog.md` 2026-10-11).

### Fixed

- Every page failed to load when the browser blocks storage: `shell.js` read the theme from
  `localStorage` without a guard. It now carries on without remembering the theme.

### Changed

- The question checks moved from `build_lessons.py` into `common.check_questions`, shared by
  Learn and Language; the quiz styles moved from `learn.js` into `site.css`. No visible change.
- `.github/workflows/pages.yml`: every action pinned to a commit SHA; CI builds and tests on
  Python 3.14 instead of 3.12 (`docs/DECISIONS.md` #2).
- `.gitignore`: extended to the workspace baseline (secrets, logs, derived data).
