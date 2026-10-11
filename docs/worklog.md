# Work log

Newest first. One entry per working session: what changed, what was decided, what was verified,
and what is still open. Decisions are recorded in full in [`DECISIONS.md`](DECISIONS.md); this
log indexes them. Behaviour-relevant changes also go in [`../CHANGELOG.md`](../CHANGELOG.md).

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
