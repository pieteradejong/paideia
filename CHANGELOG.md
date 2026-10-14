# Changelog

All notable changes to this project. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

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

### Changed

- `.github/workflows/pages.yml`: every action pinned to a commit SHA; CI builds and tests on
  Python 3.14 instead of 3.12 (`docs/DECISIONS.md` #2).
- `.gitignore`: extended to the workspace baseline (secrets, logs, derived data).
