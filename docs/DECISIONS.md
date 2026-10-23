# Decisions

Append-only. One entry per choice that closed off an alternative someone could reasonably
reopen later. Each entry names the alternatives rejected and carries a `Verified:` line that
says how the decision was checked, or `NOT YET`.

## 1. Repo setup: private, data tier A, split license kept
**Date:** 2026-10-11
**Context:** The project had been built for a month without version control. The workspace rule
is that new repos start private and pick a data tier at creation
(`dotfiles/docs/policy/security-and-privacy.md` §1, §4). The tree holds hand-curated YAML, essays,
Python and vanilla JS; nothing personal or secret. `data/raw/` holds third-party datasets
(Pleiades, Perseus) that are gitignored because they carry their own licenses and are large,
not because they are private. The README already states a split license: MIT for code,
CC BY 4.0 for `data/curated/` and `essays/`, with the canonical holder line.
**Decision:** Private GitHub repo `pieteradejong/paideia`, default branch `main`, noreply
committer identity. Data tier A: nothing private is in the tree, so there is nothing to guard;
`data/raw/` stays gitignored for license and size reasons. The split license is kept as written
because the site is built for GitHub Pages and will be public when it deploys, and the README,
LICENSE and LICENSE-CONTENT already describe it. Rejected: All Rights Reserved while private, as
`forparents` chose (that repo holds data with third-party terms; this one holds only our own
content and public-domain texts, and relicensing later would mean rewriting three files that
are already right). Rejected: public from the first push (the deploy has not been seen to work
yet, and private → public is one command).
**Verified:** 2026-10-11. `git config user.email` → the noreply address. `gate.sh scan-tree` →
no findings; the commit gate and the push gate both passed (push log: "remote visibility:
PRIVATE"). First commit `d425fd4`, 38 files, no generated or ignored path among them
(`git ls-files` checked). `gh repo view pieteradejong/paideia --json visibility` → `PRIVATE`.

## 2. CI: SHA-pinned actions, Python 3.14, security workflow; Pages deploy may wait
**Date:** 2026-10-11
**Context:** `.github/workflows/pages.yml` pinned actions by tag (`@v4`, `@v5`) and ran Python
3.12, while the local venv runs 3.14. The workspace requires every action pinned to a full
commit SHA with a `# vX.Y.Z` comment and every repo to call the reusable security workflow
(`repo-standards.md` Tier B5, `security-and-privacy.md` §9); the gate blocks a push on either.
GitHub Pages on a private repo needs a paid plan, which could not be confirmed from the CLI.
**Decision:** Pin `checkout`, `setup-python`, `configure-pages`, `upload-pages-artifact` and
`deploy-pages` to the SHAs of their current releases (v7.0.1, v7.0.0, v6.0.0, v5.0.0, v5.0.1,
resolved with `gh api` on this date); build and test on Python 3.14 so CI matches the machine
the content is written on; add `security.yml`. Keep the deploy job as written. If it fails on
visibility or plan, that is recorded here, not worked around. Rejected: dropping the deploy job
until the repo is public (the workflow's build-then-deploy shape is the project's quality gate
and should be exercised from the first push). Rejected: making the repo public to get Pages
working (decision #1). Rejected: staying on 3.12 (a version the project is never run on
locally).
**Verified:** 2026-10-11. Local: `make test` → 16 OK on Python 3.14.8; the gate accepts the
pinned workflow. Remote, first push: `security` run → success. `Build and deploy` → failure at
`actions/configure-pages` ("Get Pages site failed … verify that the repository has Pages
enabled"); install, build and the 16 tests had passed on Python 3.14 in the same job, and the
deploy job was skipped. So the pinning and the Python bump are verified. Enabling Pages was
then tried (`gh api -X POST …/pages -f build_type=workflow`) and refused with HTTP 422: "Your
current plan does not support GitHub Pages for this repository." The Pages half is therefore
blocked on visibility, not on a setting. Open in `docs/worklog.md`.

## 3. The Latin and Greek course is a tab in paideia
**Date:** 2026-10-20
**Context:** Pieter asked for a project teaching classical Greek and Latin as languages, for
adults and children, both languages in parallel. Two existing projects touch it: paideia (the
classical world; its Read tab already shows Greek and Latin line by line beside English, and its
build refuses invalid content) and forparents (a K-12 classical curriculum for parents, whose
`subjects/latin.md` and `greek.md` are unwritten stubs).
**Decision:** A Language tab in paideia, with its own curated directory
(`data/curated/language/{latin,greek}/`), build step (`build_language.py`) and view
(`language.js`). It reuses the YAML → validator → JSON pipeline, the question validator (now
`common.check_questions`, shared with Learn), the quiz styles, the theme and the Read passages
as the readings' destination. Rejected: a new standalone repo (it would copy the pipeline, the
engine and the CI, and the graded readings could not link into the Read passages). Rejected:
forparents (it is documents for parents choosing a curriculum, not an interactive course;
it should point to this course instead, an item in its `TODO.md`).
**Verified:** 2026-10-20. `./test.sh` → all green, 29 tests (16 before). A headless Chromium
walk-through of `language.html` (Playwright, run from the session scratchpad) → 19 of 19
checks pass: both languages render, the quiz completes, typed drills accept Latin without
macrons and Greek without accents in lenient mode only, review boxes survive a reload, the
young-learner mode shows chants, dark mode and a 375px viewport with no horizontal scroll, and
the page renders with storage blocked.

## 4. No recorded audio; pronunciation by IPA, comparisons and drills
**Date:** 2026-10-20
**Context:** Phonetics was asked for in the first version. Recordings are the obvious way to
teach sounds, but the workspace forbids media in git, and browser speech synthesis has no
Latin or Ancient Greek voice (an Italian voice would teach the ecclesiastical pronunciation as
if it were the only one).
**Decision:** Each letter carries IPA and a plain English comparison under every pronunciation
system: restored classical and ecclesiastical for Latin; reconstructed Attic, Erasmian and
Modern for Greek. Stress (Latin) and accent position (Greek) are drilled with questions generated
from the vocabulary, and Latin stress is computed from the macrons rather than stored.
Rejected: audio files in the repo (hard rule). Rejected: speech synthesis (wrong sounds,
presented with confidence). Left open: recordings hosted outside the repo, a separate decision
with its own licensing question, in `TODO.md`.
**Verified:** 2026-10-20. `git status` shows no media files added; `build_language.py`
refuses a letter that leaves out a pronunciation system; the stress drills render in the
browser check above.

## 5. Drills are generated from the paradigm tables, not written
**Date:** 2026-10-20
**Context:** Every answer on the site must explain itself (the rule `build_lessons.py`
enforces). Hand-writing a drill and its explanation for every cell of every table would
mean thousands of entries, each a chance for the drill and the table to disagree.
**Decision:** Each paradigm row carries one `rules` note. The build makes one typed drill per
cell, whose answer is the cell and whose explanation is the row's note plus the form. Stress
and accent questions are generated from the vocabulary in the same way. Review cards are
drawn from the same drills, so a form is spelled in exactly one place. Rejected: hand-written
drills (duplication, and drift between drill and table). Rejected: drills without explanations
(contrary to the site's one pedagogical rule).
**Verified:** 2026-10-20. `test_every_generated_drill_explains_itself` passes for all 62
drills; `test_an_empty_paradigm_cell_is_rejected` shows a missing cell stops the build.

## 6. Dependencies: newest release that has settled, not simply the newest
**Date:** 2026-10-21
**Context:** Pieter asked for a stack that is "the latest but also stable". The stack is Python
3.14, four pinned packages and no JavaScript dependencies or CDN scripts; the five GitHub Actions
were already on their latest releases (checked with `gh api .../releases/latest`).
**Decision:** Pin the newest release that is at least two weeks old and has had no patch release
after it in that line. Applied: PyYAML 6.0.2 → 6.0.3, Jinja2 3.1.4 → 3.1.6 (3.1.5 and 3.1.6
carry sandbox security fixes; this build renders only its own templates, so it was not exposed),
WeasyPrint 63.1 → 70.0 (2026-09-08, no patch since; used only by the opt-in `make pdf`).
Markdown is held at **3.10.3**, the last patch of the previous line, and not moved to 3.11.2:
3.11 (2026-09-25) has needed two patch releases since, the most recent two days ago.
Rejected: newest-everywhere (3.11.2 had not had time to settle). Rejected: leaving the old pins
(two years of fixes missed, including Jinja2's).
**Verified:** 2026-10-21. `pip check` clean; `make data` output byte-identical to the build before
the upgrade (`diff -r` on `web/data/` and `web/essays/`); `make pdf` builds the essay PDF under
WeasyPrint 70.0 (not inspected visually); `./test.sh` all green. Revisit Markdown 3.11.x once it
has gone two weeks without a patch (`TODO.md`).
