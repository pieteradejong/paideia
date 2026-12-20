# CLAUDE.md

Guidance for AI coding assistants working in this repository.

## Overview

Paideia is a static site teaching the classical world (Greece and Rome, roughly
1250 BC – AD 600) to a general modern audience, in five tabs: a zoomable
**Timeline**, a **Learn** course, a **Language** course in Latin and Greek, a
parallel-text **Read**er, and long-form **Essays**. Python validates hand-curated
YAML and emits JSON into `web/data/`; vanilla ES modules in the browser draw it. No framework, no server, no database,
no front-end build step.

Private repository. Choices that closed off an alternative are in
`docs/DECISIONS.md` (append-only, each with a `Verified:` line); behaviour-relevant
changes go under `[Unreleased]` in `CHANGELOG.md` in the same session; each working
session gets an entry in `docs/worklog.md` (newest first).

## Commands

```zsh
make init          # .venv + pip install -r requirements.txt
make data          # rebuild web/data/, web/essays/ and docs/curriculum.md
make serve         # http://localhost:8000/  (PORT=8080 to change)
make test          # contract tests
./test.sh          # every check: pins, js, links, build, reproducible, unit, gate; --quick, --fetch, --ci
make pdf           # essays to PDF in out/ (needs WeasyPrint native libs)
make sources       # list third-party datasets and licenses
make fetch         # download them into data/raw/ (gitignored)
make curriculum    # rebuild docs/curriculum.md from data/curated/curriculum.yaml (also in `make data`)
make texts         # download the curriculum's public-domain texts into data/raw/texts/ (gitignored)
make clean         # remove generated output
```

`make help` lists targets. The views fetch JSON, so `file://` does not work.

## Architecture

```
data/curated/*.yaml  ──►  scripts/build_*.py  ──►  web/data/*.json  ──►  web/js/*.js
data/curated/language/{latin,greek}/*.yaml ──► build_language.py ──► language-{latin,greek}.json
essays/*.md          ──►  scripts/build_essays.py ──► web/essays/*.html
data/curated/curriculum.yaml ──► build_curriculum.py ──► docs/curriculum.md (committed)
                             └─► fetch_texts.py      ──► data/raw/texts/ (gitignored)
```

- `web/data/` and `web/essays/` are **generated and gitignored**. Vercel rebuilds them on every
  deploy (`scripts/vercel-build.sh` → `dist/`, each page stamped with `<meta name="build-commit">`);
  production waits for CI's `tests` job (`docs/DECISIONS.md` #11).
- `web/js/shell.js` calls `shell()` at module scope, so *importing anything from
  it* installs the header, tabs and theme toggle. Every view imports from it.
- Each view is one module and one near-empty HTML file. Page-specific CSS is
  injected by the view via `document.head.insertAdjacentHTML`; only genuinely
  shared rules live in `web/css/site.css`.
- Quiz styles (`.q`, `.opt`, `.why`, `.lessonlink`, `.score`) are shared by Learn and
  Language, so they live in `site.css`; `check_questions()` in `scripts/common.py` is
  the one validator both builds use for them.
- Colour tokens are defined three times in `site.css`: bare `:root` (light),
  `@media (prefers-color-scheme: dark)` guarded by `:root:not([data-theme="light"])`,
  and `:root[data-theme="dark"]`. Adding a token means adding it in all three.

## The rule that matters

**The build refuses to emit invalid content** — non-zero exit, not a warning.
This is the whole quality mechanism, since there is no editor and no CMS between
the YAML and the published page. When adding a field to a curated file, add its
validation to the corresponding `build_*.py` at the same time.

Current validations, by file:

- `build_timeline.py` — no year 0 (there is none: -1 is 1 BC, 1 is AD 1); spans
  ordered; ids unique across eras/people/events/works *together*; `works[].author`
  resolves to a person; dates inside `meta.range`; known certainty and lane.
- `build_readings.py` — `original` and `english` the same length; notes point at
  lines that exist; `legacy` entries are exactly `[word, transliteration, gloss]`.
- `build_lessons.py` — exactly one correct option per question; **every option has
  a non-empty `why`**; reading at least 100 words (shared: `common.check_questions`).
- `build_language.py` — the question rules above for every unit; every paradigm cell
  filled (or `defective` with a reason) and every row with a `rules` note; forms in the
  right script (Latin letters + macrons; NFC polytonic Greek); principal parts, genitive
  and gender by part of speech; Latin `stress_position` agrees with the penult rule;
  Greek accents obey the accent rules the spelling can settle; a graded reading uses
  only words taught by then (else `glossed`), aligns line for line, and `leads_to` an
  existing passage; each paradigm introduced exactly once. Drills and stress/accent
  questions are generated from the tables and the vocabulary, never hand-written.
- `build_curriculum.py` — reading ids unique across strands and stages; every reading has a free text, an
  edition to buy or a page in this site; every ISBN-13 passes its checksum; URLs are https; a `modern` (in
  copyright) reading has no download; every download names the text it `expect`s, which `fetch_texts.py`
  checks so a wrong Gutenberg number fails loudly; `paideia:` references resolve; each stage's hours fit
  its weeks at `reading_hours_per_week` (±15%); the four cycle years are all covered. Week numbers are
  computed from hours, never written. `docs/curriculum.md` is generated but committed;
  `test_curriculum_md_is_up_to_date` fails if it is stale.

`tests/test_build.py` has a `BuildRefuses` class that feeds broken YAML to each
validator and asserts it exits 1. If you add a validation, add its test there.

## Editorial conventions

- **Certainty is a first-class field.** Every date is `attested`, `conventional`,
  `traditional` or `disputed`, and the timeline colours by it rather than by
  category. Do not add a dated entry without deciding which it is.
- **Every quiz option explains itself** — including the wrong ones, including the
  obviously wrong ones. The build enforces this; do not work around it.
- **Neither reverence nor dismissal.** Slavery and exclusion are stated plainly in
  the political material rather than footnoted. See README "Editorial position"
  and do not soften it.
- **The translations in `readings.yaml` are this project's own** plain rendering,
  CC BY 4.0, not quotations of published ones. Keep it that way — it avoids both
  copyright and misattribution — and keep `standard` and `perseus` filled in.

## Gotchas

- **`test.sh` step functions:** `run_step` turns `set -e` off, so a function's status is its
  last command's. End every earlier command in a step with `|| return 1`, or a failure passes.
- **`node --check file.js` is not a syntax check here:** it exits 0 on a broken file once the
  file contains an `import`. `test.sh` pipes each file to `node --input-type=module --check`.
- **YAML and colons.** Quiz text is full of sentences containing `: `, which YAML
  reads as a mapping. `text:`, `why:` and `prompt:` values in `lessons.yaml` are
  double-quoted for this reason. Keep quoting them.
- **Duplicate ids across categories.** `timeline.yaml` ids share one namespace, so
  Plato's *Republic* is `plato-republic` — `republic` is the Roman one. The build
  catches collisions.
- **`make pdf` is opt-in** because WeasyPrint needs native libraries
  (`brew install pango cairo gdk-pixbuf libffi`). `build_essays.py` skips PDFs with
  a clear message rather than failing the build.
- **localStorage key is versioned** (`paideia.progress.v1`). Changing the question
  or option ordering invalidates stored answers; bump the key deliberately if so.
- **Greek must be NFC.** Paste from another source can arrive decomposed or with the
  oxia variants (U+1F71); the build refuses it. Normalise the file with
  `unicodedata.normalize("NFC", ...)` rather than fixing characters by hand.
- **Language progress has its own key** (`paideia.language.v1`), shared by both
  languages. Drill ids are `paradigm:row:col`, so renaming a row orphans its progress.
- **Essay pages live one directory down.** `shell.js` detects `/essays/` in the
  path to fix relative links; a new nested directory needs the same handling.

## Licensing

Split: MIT for code (`LICENSE`), CC BY 4.0 for `data/curated/` and `essays/`
(`LICENSE-CONTENT`). Ancient texts are public domain. Third-party data in
`data/raw/` keeps its own license — see README "Sources". Do not relicense or
vendor third-party data into `data/curated/`.
