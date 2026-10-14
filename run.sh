#!/usr/bin/env bash
# run.sh — the project's entry points; every command wraps a Makefile target. Run ./init.sh first.
#   ./run.sh                 same as `serve`
#   ./run.sh serve           static server for web/ on http://localhost:${PORT:-8000}/   (make serve)
#   ./run.sh data            rebuild web/data/ and web/essays/ from data/curated/ + essays/ (make data)
#   ./run.sh pdf             rebuild, and render each essay to PDF in out/ (needs WeasyPrint libs)
#   ./run.sh sources         list the third-party datasets and their licenses
#   ./run.sh fetch           download them into data/raw/ (gitignored; network)
#   ./run.sh test [flags]    every check (./test.sh)
#   ./run.sh clean           remove generated output (data/raw/ is kept)
set -euo pipefail
cd "$(dirname "$0")"

cmd="${1:-serve}"
[ $# -gt 0 ] && shift
case "$cmd" in
    -h|--help|help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    test) exec ./test.sh "$@" ;;
esac

[ -x .venv/bin/python ] || { echo "No .venv/: run ./init.sh first" >&2; exit 1; }

case "$cmd" in
    serve|data|pdf|sources|fetch|clean) exec make "$cmd" ;;
    *) echo "Unknown command: $cmd" >&2; echo >&2; sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2 ;;
esac
