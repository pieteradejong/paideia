#!/usr/bin/env bash
# test.sh — every check in one place. Exit 0 = all green = safe to commit.
# Mirrors .github/workflows/pages.yml (build, then test); `./run.sh test` runs this.
#   ./test.sh            compile, build web/data/ + web/essays/ from the curated sources, contract tests
#   ./test.sh --quick    compile and contract tests only (uses the existing build output)
#   ./test.sh --fetch    also `make fetch` first (network: downloads the third-party datasets)
# Every step runs even after an earlier failure; a summary table lists them all.
set -euo pipefail
cd "$(dirname "$0")"

QUICK=0; FETCH=0
for arg in "$@"; do
    case "$arg" in
        --quick) QUICK=1 ;;
        --fetch) FETCH=1 ;;
        -h|--help) sed -n '2,7p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "Unknown option: $arg (see ./test.sh --help)" >&2; exit 2 ;;
    esac
done

if [ -t 1 ]; then GREEN='\033[0;32m'; RED='\033[0;31m'; YELLOW='\033[1;33m'; BOLD='\033[1m'; RESET='\033[0m'
else GREEN=''; RED=''; YELLOW=''; BOLD=''; RESET=''; fi

VENV=.venv
PY="$VENV/bin/python"
[ -x "$PY" ] || { echo "No $VENV/: run ./init.sh first" >&2; exit 1; }

LOG_DIR="$(mktemp -d "${TMPDIR:-/tmp}/paideia-test.XXXXXX")"
trap 'rm -rf "$LOG_DIR"' EXIT

NAMES=(); RESULTS=(); SECONDS_TAKEN=()
record() { NAMES+=("$1"); RESULTS+=("$2"); SECONDS_TAKEN+=("$3"); }
run_step() {
    local name="$1"; shift
    local log="$LOG_DIR/$name.log" start end rc
    printf '%b▶ %s%b\n' "$BOLD" "$name" "$RESET"
    start=$(date +%s)
    set +e; ( "$@" ) > "$log" 2>&1; rc=$?; set -e
    end=$(date +%s)
    if [ "$rc" -eq 0 ]; then record "$name" PASS $((end - start))
    else
        record "$name" FAIL $((end - start))
        printf '%b  failed (exit %s) — last 40 lines:%b\n' "$RED" "$rc" "$RESET"
        tail -n 40 "$log" | sed 's/^/    /'
    fi
}
skip_step() { printf '%b▶ %s — skipped (%s)%b\n' "$YELLOW" "$1" "$2" "$RESET"; record "$1" "SKIP: $2" 0; }

check_python() {
    "$PY" -c 'import sys; assert sys.version_info >= (3, 11), sys.version; print(sys.version.split()[0])'
    "$PY" -m pip check
}
check_secrets() {
    local tracked
    tracked="$(git ls-files | grep -E '(^|/)\.env(\..+)?$' | grep -vE '\.env\.(example|template)$' || true)"
    [ -z "$tracked" ] || { echo "env files must never be tracked:"; echo "$tracked"; return 1; }
    echo "no tracked env files"
}
check_shell() {
    local f rc=0
    for f in ./*.sh; do bash -n "$f" || rc=1; /bin/bash -n "$f" || rc=1; done
    if command -v shellcheck >/dev/null 2>&1; then shellcheck -S warning ./*.sh || rc=1
    else echo "shellcheck not installed — syntax-checked only (brew install shellcheck)"; fi
    return $rc
}
check_compile() { "$PY" -m compileall -q scripts tests; }

run_step python  check_python
run_step secrets check_secrets
run_step shell   check_shell
run_step compile check_compile
if [ "$FETCH" -eq 1 ]; then run_step fetch make fetch; else skip_step fetch "pass --fetch (network)"; fi
if [ "$QUICK" -eq 1 ]; then skip_step build "--quick"; else run_step build make data; fi
run_step unit make test

printf '\n%bSTEP           TIME  RESULT%b\n' "$BOLD" "$RESET"
failed=0; i=0
while [ "$i" -lt "${#NAMES[@]}" ]; do
    case "${RESULTS[$i]}" in
        PASS) colour="$GREEN" ;; FAIL) colour="$RED"; failed=$((failed + 1)) ;; *) colour="$YELLOW" ;;
    esac
    printf '%-14s %4ss  %b%s%b\n' "${NAMES[$i]}" "${SECONDS_TAKEN[$i]}" "$colour" "${RESULTS[$i]}" "$RESET"
    i=$((i + 1))
done
if [ "$failed" -gt 0 ]; then printf '\n%b%d step(s) failed%b\n' "$RED" "$failed" "$RESET"; exit 1; fi
printf '\n%ball green%b\n' "$GREEN" "$RESET"
