# Changelog

All notable changes to this project. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Repository: first commit of the site, validators, tests and workflows as a private GitHub
  repo (`docs/DECISIONS.md` #1).
- `.github/workflows/security.yml`: the workspace's reusable security workflow (gitleaks plus
  the gate) on every push and pull request.
- `docs/DECISIONS.md` and this changelog.

### Changed

- `.github/workflows/pages.yml`: every action pinned to a commit SHA; CI builds and tests on
  Python 3.14 instead of 3.12 (`docs/DECISIONS.md` #2).
- `.gitignore`: extended to the workspace baseline (secrets, logs, derived data).
