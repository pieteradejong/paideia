#!/usr/bin/env bash
# init.sh — everything needed to work on paideia. Idempotent; exit 0 = ready.
#   ./init.sh            .venv/ with the pinned dependencies (what `make init` does, but reusing the venv)
#   ./init.sh --clean    rebuild .venv/ from scratch
# Not here: `make fetch` (third-party datasets into data/raw/) and the native libs WeasyPrint
# needs for `make pdf` — see README.
set -euo pipefail
cd "$(dirname "$0")"

CLEAN=0
for arg in "$@"; do
    case "$arg" in
        --clean) CLEAN=1 ;;
        -h|--help) sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "Unknown option: $arg (see ./init.sh --help)" >&2; exit 2 ;;
    esac
done

VENV=.venv

# CI builds on 3.15 (docs/DECISIONS.md #7); anything from 3.11 works. Prefer the newest present.
pick_python() {
    local c
    for c in python3.15 python3.14 python3.13 python3.12 python3.11 python3; do
        if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
            echo "$c"; return 0
        fi
    done
    echo "Python 3.11+ is required" >&2; return 1
}

if [ "$CLEAN" -eq 1 ]; then echo "== clean: removing $VENV/"; rm -rf "$VENV"; fi
if [ -x "$VENV/bin/python" ] && "$VENV/bin/python" -c 'import sys' >/dev/null 2>&1; then
    echo "== venv: reusing $VENV/ ($("$VENV/bin/python" -c 'import sys; print(".".join(map(str, sys.version_info[:3])))'))"
else
    [ -d "$VENV" ] && { echo "== venv: $VENV/ is broken, rebuilding"; rm -rf "$VENV"; }
    PY="$(pick_python)"
    echo "== venv: creating $VENV/ with $PY"
    "$PY" -m venv "$VENV"
fi
echo "== pip: requirements.txt (pinned)"
"$VENV/bin/python" -m pip install --quiet --disable-pip-version-check -r requirements.txt

echo "ready:"
echo "  ./test.sh         every check"
echo "  ./run.sh data     rebuild web/data/ and web/essays/"
echo "  ./run.sh          serve web/ on http://localhost:8000/"
