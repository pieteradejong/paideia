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

## 7. Python 3.15 locally and in CI
**Date:** 2026-11-16
**Context:** Homebrew removed Python 3.14 from this machine (it upgraded `python3` to 3.15.2 on
2026-10-27), so `.venv/` pointed at a missing interpreter and nothing could build or test. CI was
pinned to 3.14 (#2) and `test.sh`'s `python` step requires the venv to match CI. Pieter asked to move
to 3.15, the latest stable line, and verify the templates still work.
**Decision:** CI's `python-version` is `'3.15'`; `init.sh` tries `python3.15` first. The four
pinned packages are unchanged: all install and run on 3.15.2. This revises the Python version in #2.
Rejected: reinstalling `python@3.14` only for this repo (a second interpreter kept for one project,
and the move would only be postponed). The 3.15 line is about six weeks old (3.15.0 in October,
3.15.2 now), past the two-week settling rule in #6.
**Verified:** 2026-11-16. `./init.sh` → `creating .venv/ with python3.15`; `pip check` clean;
`./test.sh` → python, pins, secrets, shell, compile, js, links, build, reproducible, unit all PASS;
`make pdf` renders the essay PDF under WeasyPrint 70.0 / cffi 2.1.1 and its first page was checked by
eye (headings, italics, typographic quotes intact). GitHub runner: verified 2026-12-20,
run 50623569499 green on CPython 3.15.2.

## 8. The curriculum is YAML that generates a committed markdown file
**Date:** 2026-11-16
**Context:** Pieter asked for a classical-education curriculum, with materials, as markdown in this
repo (staged: Greece and Rome as the core, then the canon forward; adult and young-learner paces).
A reading plan fails in ways a reader only finds at the moment of reading: a link to nothing, an
ISBN for a different book, a reading with no way to get it, weeks that do not add up.
**Decision:** `data/curated/curriculum.yaml` is the source; `scripts/build_curriculum.py` validates it
and writes `docs/curriculum.md`, which is committed so it reads on GitHub without a build. Week
numbers are computed from per-reading hour estimates at `reading_hours_per_week`, never written.
The young-learner pace is the four-year history cycle taken three times (ages 6-9, 10-13, 14-17);
each stage is one year of it. The download list for `make texts` comes from the same file.
Rejected: hand-written markdown (nothing checks it, and the download list would be a second copy).
Rejected: a Curriculum tab in the site for now (a view is more work than the content justifies
until the list has settled; left open in `TODO.md`). Rejected: generating the markdown into a
gitignored path (Pieter asked for markdown in the repo; a stale copy is caught by a test instead).
**Verified:** 2026-11-16. `make curriculum` → `docs/curriculum.md 51 KB (4 strands, 6 stages,
16 units, 75 readings)`; seven `BuildRefuses` cases (duplicate id, ISBN checksum, no materials,
dangling site reference, download of an in-copyright work, download without `expect`, hours that do
not fit the weeks) and `test_curriculum_md_is_up_to_date` pass (`make test` → 37 OK). The validator
caught the first draft's weeks: 568 reading hours had been declared as 178 weeks; corrected to 95.

## 9. Materials: public-domain translations for free, verified modern editions to buy
**Date:** 2026-11-16
**Context:** Pieter chose free public-domain texts, recommended editions to buy, and local copies.
Public-domain English translations are mostly Victorian (the reader uses its own renderings for
this reason, README "On the translations"); modern translations are better but in copyright.
**Decision:** Each reading gives the original where Perseus/Scaife has it, the best public-domain
translation (Project Gutenberg first, then Wikisource, LacusCurtius, MIT Classics), and one or two
modern editions to buy. Gutenberg numbers were taken from Project Gutenberg's own catalogue
(`pg_catalog.csv`), not from memory, and each download carries an `expect` string that
`fetch_texts.py` checks. Every ISBN-13 was confirmed against publisher, library (Open Library,
WorldCat, HathiTrust) or several bookseller listings on 2026-11-16 by three research passes, and the
build checks every checksum. A work still in copyright (`modern: true`) is buy-only.
Rejected: ISBNs from memory (three corrections were needed: the Oresteia is *Aeschylus II* in the
Chicago 3rd edition, Cress's 4th edition is the combined Discourse and Meditations, and *Roma
Aeterna* is in a 2nd edition). Rejected: linking pirate or grey-market copies of modern translations.
**Verified:** 2026-11-16. 68 editions checked, all CONFIRMED or CORRECTED, none left unconfirmed;
`build_curriculum.py` passes every ISBN checksum. In-print status rests on retailer listings, not
publisher stock checks; the Aristophanes *Four Plays* (Plume) may be print-on-demand (noted inline).

## 10. Curriculum texts download to data/raw/texts/, checked, not backed up
**Date:** 2026-11-16
**Context:** Pieter asked for downloaded copies on disk as well as links. The texts are public
domain but third-party files (Gutenberg's licence header, Perseus CC BY-SA), and they are large.
**Decision:** `make texts` (`scripts/fetch_texts.py`) saves every `download` in `curriculum.yaml`
to `data/raw/texts/<reading-id>-<n>.<ext>` (young-learner texts: `-young-<n>`), the names
`docs/curriculum.md` prints, one request at a time with a 2 s pause and a plain client name. Each
file must contain its `expect` text in the first 20 KB or it is not saved. `data/raw/` is already
gitignored. The folder is rebuildable from the YAML, so it is **not** added to
`~/docs/.backup/dev-includes.txt`. Rejected: committing the texts (third-party files, 69 MB, and the
repo's no-large-files rule). Rejected: Gutenberg's rsync mirror (whole-collection tool; 86 files do
not need it).
**Verified:** 2026-11-16. First run: 84 of 86 saved; the two failures were real errors the checks
were built to catch (Gutenberg 21076 has no plain text, so it now downloads HTML; the Perseus Iliad
XML titles itself Ἰλιάς, so its `expect` is now its CTS id). Second run: 86 of 86, 69 MB;
`git status --ignored data/raw` → `!! data/raw/`; the Burke volume contains "Revolution in France".
`fetch_texts.py --check-links` → 182 of 205 URLs answer; all 23 failures are `scaife.perseus.org`,
where TLS handshakes failed from this machine and from WebFetch alike (www.perseus.tufts.edu too) —
a Perseus-side outage. The 23 URNs were instead confirmed against the Perseus `canonical-greekLit` /
`canonical-latinLit` catalogues on GitHub (each `__cts__.xml` names the expected work); Sappho's
`tlg0009.tlg001` was not there and its Scaife link was dropped. Scaife pages: Verified NOT YET until
the check is re-run (`TODO.md`).

## 11. Vercel serves the site, not GitHub Pages
**Date:** 2026-12-20
**Context:** Pieter asked for the curriculum in the site, the site deployed, and the repo public.
Pages was blocked while the repo was private (#2); once public, the old `pages.yml` would have
started publishing by itself. Every other web project here deploys to Vercel through one pipeline
(`dotfiles/docs/deploy-pipeline.md`): Deployment Checks hold production until CI is green, and a
`live` job confirms production serves the pushed commit.
**Decision:** Vercel builds the site (`scripts/vercel-build.sh`: its own `python3`, the three
build-time packages pinned in `requirements.txt`, WeasyPrint left out) into `dist/`, stamps
`<meta name="build-commit">` into every page, and serves it with security headers (`vercel.json`).
`pages.yml` is removed; `ci.yml` has the `tests` job the Deployment Checks name and the `live`
job. The project is `paideia-padj`, because `paideia.vercel.app` is someone else's site. This
replaces the Pages deploy in #2.
Rejected: GitHub Pages once public (a second deploy path with no Deployment Checks, no live check,
and a free-plan site that a later visibility change takes down without retracting). Rejected:
building in GitHub Actions and uploading with `vercel deploy --prebuilt` (the build needs nothing
Vercel's image lacks, so a deploy token in GitHub would buy nothing).
**Verified:** NOT YET on Vercel. Locally, 2026-12-20: `./test.sh` `deploy-build` step → every page in
`dist/` stamped, `web/` unchanged; `vercel-project init --name paideia-padj --dry-run` plans the
project, Git connection and the three Deployment Checks; `curl https://paideia.vercel.app/` → 200 with
another site's title, `paideia-padj.vercel.app` → 404 (free).

## 12. The great-books photo becomes electives, not core
**Date:** 2026-12-20
**Context:** Pieter shared a photograph of a great-books shelf and asked to add it to this
curriculum. About half its legible spines were already in the plan; 30 works were not, a third of
them Indian, Chinese and Japanese classics, which the editorial position had placed out of scope
("their own course").
**Decision:** Ptolemy's *Almagest* (Book I), Archimedes (three treatises) and Newton's *Principia*
(definitions, laws, Book I §§1-3, General Scholium) join the quadrivium strand. The other 27 go in a
new `electives` section: four shelves (science, philosophy, literature, Asia), validated like every
reading but with no week numbers, so the 95-week schedule does not move. The position paragraph
now calls the Asia shelf a first step towards that other course. Spines too blurred to read with
confidence (four, including *Emma* and Kant's *Prolegomena*) were left out. Editions and free texts
were researched by four parallel passes under the rules of #9 (Gutenberg numbers from
`pg_catalog.csv`, each `expect` checked on the fetched file, every ISBN matched against a fetched
record); one ISBN whose records disagreed (Freud, Norton) was dropped.
Rejected: adding them to the stages (356 more reading hours, about 60 weeks at 6 a week, turning a
two-and-a-half-year plan into four). Rejected: a new repo `classics-curriculum` (this repo already
is the classics curriculum). Rejected: an Asia stage in the schedule (the plan's scope is a
decision of its own, and a stage needs the selection care the core got, not one research pass).
**Verified:** 2026-12-20. `build_curriculum.py` → 78 readings, 27 electives, every ISBN checksum
passes; spot check of eight ISBNs against Open Library (`curl https://openlibrary.org/isbn/<n>.json`)
→ seven match title and publisher, the eighth is the dropped Freud; both Standard Ebooks pages used
(Faulkner, Yeats) answer 200; two new `BuildRefuses` tests (an elective reusing a scheduled id, a
shelf with no readings) and `CurriculumPage` pass. The electives' links have not been through
`fetch_texts.py --check-links` yet (`TODO.md`).

## 13. The repo is public
**Date:** 2026-12-20
**Context:** Pieter asked for the repo to be made public along with the deploy. It was private
since #1; the content was always meant for a general reader (README, the editorial position), and
the code and content licences (`LICENSE`, `LICENSE-CONTENT`) were in the first commit.
**Decision:** Public, after the go-public checklist (`dotfiles/docs/policy/security-and-privacy.md`
§5): history, identities and secrets audited; the workspace audit read; the account-wide GitHub
sweep green. The public baseline is applied to this repo: secret scanning and push protection,
private vulnerability reporting, CodeQL default setup, ruleset `baseline-main` (no deletion or
force-push of `main`); Dependabot alerts and a read-only workflow token were already on. The docs
keep their mentions of the private `forparents` repo and of workspace paths: they name things,
reveal nothing of their contents, and are in the history in any case.
Rejected: rewriting history to remove those mentions (pushed history is never rewritten, and there
is nothing in them to protect). Rejected: staying private and deploying anyway (Pieter asked for
public; Vercel would serve the site either way).
**Verified:** 2026-12-20. `git log --all --format='%ae%n%ce' | sort -u` → only the noreply address;
`gitleaks git --redact .` → 9 commits, no leaks; `git grep` for home paths, emails, phone numbers
and private IPs → none; `dev-audit.sh --github --history` → no FAIL for paideia (WARNs handled or in
`TODO.md`); `github-security-sweep.sh --apply --only dep` → 40 repos given Dependabot alerts, then
`--check` → 0 need changes; `gh repo view --json visibility` → `PUBLIC`; read back: secret scanning
and push protection enabled, private vulnerability reporting true, CodeQL `configured`, ruleset
`baseline-main` present. Secret-scanning extras (non-provider patterns, validity checks) stayed
disabled after the PATCH: not offered here.
