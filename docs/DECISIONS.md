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
