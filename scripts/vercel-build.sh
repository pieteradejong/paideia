#!/usr/bin/env bash
# Vercel's build command (vercel.json): install the three build-time packages, build the
# site from data/curated/ and essays/ into web/, copy web/ to dist/, and stamp the deployed
# commit into every page as <meta name="build-commit">, which the CI `live` job polls for
# (dotfiles/docs/deploy-pipeline.md §3). WeasyPrint is left out: only `make pdf` uses it.
#
#   ./scripts/vercel-build.sh          build dist/ (on Vercel, or locally with .venv/)
#   ./scripts/vercel-build.sh --help   this text
set -euo pipefail
cd "$(dirname "$0")/.."

case "${1:-}" in
    -h|--help) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    "") ;;
    *) echo "Unknown argument: $1 (try --help)"; exit 2 ;;
esac

sha="${VERCEL_GIT_COMMIT_SHA:-$(git rev-parse HEAD 2> /dev/null || echo unknown)}"
case "$sha" in *[!0-9a-f]*) [ "$sha" = unknown ] || { echo "unexpected commit sha: $sha"; exit 1; } ;; esac

if [ -n "${VERCEL:-}" ]; then
    # Vercel's image: its python3 is managed by uv and refuses a system-wide pip install
    # (PEP 668), so the build packages go into a throwaway venv, at the versions
    # requirements.txt pins.
    venv="$(mktemp -d)/venv"
    python3 -m venv "$venv"
    PY="$venv/bin/python"
    reqs="$(mktemp)"; grep -v -i "^weasyprint" requirements.txt > "$reqs"
    "$PY" -m pip install --quiet --disable-pip-version-check -r "$reqs"
else
    PY=./.venv/bin/python
    [ -x "$PY" ] || { echo "no .venv/: run ./init.sh first"; exit 1; }
fi
echo "building with $("$PY" --version)"
"$PY" scripts/build_all.py

rm -rf dist
cp -R web dist
find dist -name '*.html' -print0 | while IFS= read -r -d '' page; do
    # The pages are fragments without a <head> tag: the stamp goes after the charset line.
    sed -i.bak "s#<meta charset=\"utf-8\">#<meta charset=\"utf-8\">\\
<meta name=\"build-commit\" content=\"$sha\">#" "$page"
    rm -f "$page.bak"
done
for page in dist/index.html dist/curriculum.html; do
    grep -q "<meta name=\"build-commit\" content=\"$sha\">" "$page" \
        || { echo "build-commit meta tag missing from $page"; exit 1; }
done
echo "dist/ built for commit $sha"
