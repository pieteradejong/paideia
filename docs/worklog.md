# Work log

Newest first. One entry per working session: what changed, what was decided, what was verified,
and what is still open. Decisions are recorded in full in [`DECISIONS.md`](DECISIONS.md); this
log indexes them. Behaviour-relevant changes also go in [`../CHANGELOG.md`](../CHANGELOG.md).

## 2026-10-27: test.sh hardened; no merge with forparents

### Requests, in order

1. "Any point in merging them?" (this repo and `forparents`). No: the reasons are in
   `forparents/DECISIONS.md` #18, consistent with #3 here.
2. "Write comprehensive test.sh for both", "give some good CI/CD suggestions", "commit and push
   both", "document everything in markdown".

State at open: `main` clean and level with `origin`, so the `TODO.md` push item of 2026-10-20
had already been done; it is ticked.

### Changes

- `test.sh` steps `pins`, `js`, `links`, `reproducible` and `gate`, and a `--ci` flag. `python`
  now requires the version in `pages.yml` (3.14); `secrets` refuses tracked build output or raw
  data. Commit `7346df9`, pushed.
- Two traps found while testing the tests, now in `../CLAUDE.md` § Gotchas: `node --check
  file.js` passes a broken file once it contains an `import`, and a `run_step` function's
  status is only its last command's.

### Verified

| What | How | Result |
|---|---|---|
| Suite | `./test.sh` | all green; `fetch` skipped by design |
| New checks bite | a copy in the session scratchpad, one fault at a time | caught: JS syntax error, missing script, broken doc link, `>=` pin, installed version ≠ pin, tag-pinned action, CI Python ≠ venv Python, a timestamp in the build output |
| Docs | `doc-dupes` on every file written | clean |
| CI | runs for `7346df9` | see CI status |

### CI status

Runs 40518512801 (Build and deploy) and 40518514870 (security) for `7346df9`: security
success. Build and deploy **failure** at `configure-pages` ("Get Pages site failed ... Not
Found"); Install, Build and Test succeeded. Expected: Pages cannot be enabled while the repo is
private, and every Build and deploy run has failed this way (`5a352fe`, `d46ffed`, `03e1615`,
`7346df9`; `TODO.md` 2026-10-11, `DECISIONS.md` #2). While that stands, CI is red on every push
whatever the tests say, so a real test failure would not stand out.

### CI/CD suggestions made (not adopted yet)

As `TODO.md` items: CI runs `./test.sh --ci` instead of its own Build and Test steps; a headless
smoke test of each page, and ruff. The Pages deploy is still blocked while the repo is private
(`DECISIONS.md` #2), and the Vercel pipeline in `dotfiles/docs/deploy-pipeline.md` is the
alternative to making the repo public.

### Open

In [`../TODO.md`](../TODO.md).

## 2026-10-20: the Language tab (Latin and Greek), phase 1

### Requests, in order

1. "I want to build a project on classical education. Do we have anything on this?" Answer:
   this repo and `forparents`. Pieter then narrowed it: education in classical Greek and Latin
   as languages.
2. Plan agreed in plan mode: a tab in paideia; adults and children; both languages in
   parallel; grammar, paradigms with drills, vocabulary with spaced review, graded readings,
   and phonetics.

State at open: `main` one commit ahead of `origin` (`d46ffed`, init/test/run scripts),
otherwise clean. Not pushed this session.

### Changes

- Phase 1 of the plan in `docs/language-course.md`: the engine, plus units 0 and 1 of each
  language (42 words, 5 paradigms, 62 generated drills, 20 grammar questions).
- `common.check_questions` now holds the question rules for Learn and Language; quiz styles
  moved to `site.css`.
- `shell.js` no longer breaks every page when storage is blocked.
- Decisions #3 (where the course lives), #4 (no audio), #5 (generated drills).

### Verified

- `./test.sh` → all green; `make test` → 29 OK.
- Headless Chromium (Playwright from another project's `node_modules`, script in the session
  scratchpad, not committed) → 19 of 19 checks; details in `DECISIONS.md` #3. The Claude in
  Chrome extension was not connected, so nothing was clicked through in a real browser window.

### Open

In [`../TODO.md`](../TODO.md).

## 2026-10-11: first commit, private repo, CI brought to the workspace standard

### Requests, in order

1. "Do we have any classical education projects?" Answer: this one (the ancient world for a
   general reader) and `forparents` (a K-12 classical curriculum for parents).
2. "Go to projects/paideia." State at open: not a git repo; no decisions or changelog file; the
   Pages workflow pinned actions by tag and lacked the security workflow; 16 tests passing.
3. "Make it a private git repo." The programs comparison Pieter also asked for went to
   `forparents/curriculum/programs.md`, not here (its DECISIONS.md #17 says why).
4. "Document all decisions and changes in markdown." This file, plus the entries below.

### Changes

- `git init -b main`; first commit `d425fd4`, 38 files, noreply committer identity. Pushed to
  the new private repo `pieteradejong/paideia`.
- `.gitignore`: workspace baseline added (secrets, logs, derived data) on top of the project's
  own entries (`data/raw/`, `web/data/`, `web/essays/`, `out/`).
- `.github/workflows/security.yml`: new; calls the workspace's reusable security workflow.
- `.github/workflows/pages.yml`: all five actions pinned to commit SHAs with version comments;
  Python 3.12 → 3.14.
- `docs/DECISIONS.md` (#1 repo setup, #2 CI), `CHANGELOG.md`, this file; `CLAUDE.md` points at
  them.
- Private register `dotfiles/private/registers/repos.md`: the `paideia` row now says own,
  private, 2026-10-11 (committed there on branch `goals`, not pushed).

### Verified

- `gate.sh scan-tree` → no findings; commit and push passed the gate ("remote visibility:
  PRIVATE").
- `make test` → 16 OK on Python 3.14.8 locally.
- `gh repo view --json visibility` → `PRIVATE`.
- First CI runs: `security` → success. `Build and deploy` → **failure** in the build job at
  `actions/configure-pages`: "Get Pages site failed … verify that the repository has Pages
  enabled". Install, build and the 16 tests passed on Python 3.14 before that step. The deploy
  job was skipped.

### Open

- **Pages cannot be enabled on this repo while it is private.** Tried, with Pieter's go-ahead:
  `gh api -X POST repos/pieteradejong/paideia/pages -f build_type=workflow` → HTTP 422, "Your
  current plan does not support GitHub Pages for this repository." Two ways out remain: make
  the repo public (decision #1 rejected this for now; it is one command when wanted), or split
  the workflow so build and test run on every push and the Pages steps only once a site exists.
  Until one is chosen, `Build and deploy` stays red at the configure-pages step and `security`
  is the green check to watch.
- The map view, Perseus verification of the passages and the `order` question type remain the
  README's "Not built yet" list; nothing there changed this session.
