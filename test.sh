#!/usr/bin/env bash
# test.sh — every check in one place. Exit 0 = all green = safe to commit.
# Mirrors .github/workflows/pages.yml (build, then test); `./run.sh test` runs this.
#   ./test.sh            compile, build web/data/ + web/essays/ from the curated sources, contract tests
#   ./test.sh --quick    compile and contract tests only (uses the existing build output)
#   ./test.sh --fetch    also `make fetch` and check every curriculum link (network)
#   ./test.sh --ci       skip the local security gate (CI runs it in its own job)
# Every step runs even after an earlier failure; a summary table lists them all.
set -euo pipefail
cd "$(dirname "$0")"

QUICK=0; FETCH=0; CI_MODE=0
for arg in "$@"; do
    case "$arg" in
        --quick) QUICK=1 ;;
        --fetch) FETCH=1 ;;
        --ci) CI_MODE=1 ;;
        -h|--help) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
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

# The venv runs the Python CI uses (.github/workflows/pages.yml), with the pinned packages.
check_python() {
    local want
    want="$(sed -nE "s/^[[:space:]]*python-version:[[:space:]]*'?([0-9.]+)'?.*/\1/p" .github/workflows/pages.yml)"
    "$PY" -c "import sys; v='%d.%d' % sys.version_info[:2]; assert v == '$want', (v, '$want'); print(sys.version.split()[0])" || return 1
    "$PY" -m pip check
}

# Exact pins everywhere: every requirement is name==version and installed at that version, and
# every third-party action is pinned by a 40-character commit SHA (own reusable workflows may
# track @main).
check_pins() {
    local bad
    bad="$(grep -vE '^[[:space:]]*(#|$)' requirements.txt | grep -vE '^[A-Za-z0-9_.-]+==[^[:space:]]+$' || true)"
    [ -z "$bad" ] || { echo "requirements not pinned exactly:"; echo "$bad"; return 1; }
    "$PY" - <<'PY'
from importlib.metadata import version
from pathlib import Path
bad = []
for line in Path("requirements.txt").read_text().splitlines():
    if line.strip() and not line.startswith("#"):
        name, want = line.split("==")
        if version(name) != want:
            bad.append(f"{name}: installed {version(name)}, pinned {want} (./init.sh)")
if bad:
    raise SystemExit("\n".join(bad))
PY
    [ $? -eq 0 ] || return 1
    bad="$(grep -hnE '^[[:space:]]*-?[[:space:]]*uses:' .github/workflows/*.yml \
        | grep -vE 'uses:[[:space:]]*[^@[:space:]]+@[0-9a-f]{40}([[:space:]]|$)' \
        | grep -vE 'uses:[[:space:]]*pieteradejong/' || true)"
    [ -z "$bad" ] || { echo "actions not pinned by commit SHA:"; echo "$bad"; return 1; }
    echo "requirements pinned and installed; third-party actions pinned by SHA"
}
check_secrets() {
    local tracked
    tracked="$(git ls-files | grep -E '(^|/)\.env(\..+)?$' | grep -vE '\.env\.(example|template)$' || true)"
    [ -z "$tracked" ] || { echo "env files must never be tracked:"; echo "$tracked"; return 1; }
    tracked="$(git ls-files web/data web/essays data/raw out)"
    [ -z "$tracked" ] || { echo "generated or third-party data must not be tracked:"; echo "$tracked"; return 1; }
    echo "no tracked env files, build output or raw data"
}
check_shell() {
    local f rc=0
    for f in ./*.sh; do bash -n "$f" || rc=1; /bin/bash -n "$f" || rc=1; done
    if command -v shellcheck >/dev/null 2>&1; then shellcheck -S warning ./*.sh || rc=1
    else echo "shellcheck not installed — syntax-checked only (brew install shellcheck)"; fi
    return $rc
}
check_compile() { "$PY" -m compileall -q scripts tests; }


# The views are plain ES modules with no build step, so a syntax error ships unless caught here.
check_js() {
    command -v node >/dev/null 2>&1 || { echo "node not installed: cannot syntax-check web/js/"; return 1; }
    local f rc=0
    # Read as a module from stdin: `node --check file.js` passes a broken file once it has an import.
    for f in web/js/*.js; do node --input-type=module --check < "$f" || { echo "^ in $f"; rc=1; }; done
    return $rc
}

# Every local script and stylesheet a page loads exists; every relative link in the docs resolves.
check_links() {
    "$PY" - <<'PY'
import re
from pathlib import Path
errors, n = [], 0
for page in sorted(Path("web").glob("*.html")):
    for ref in re.findall(r'(?:src|href)="([^"#?]+)', page.read_text()):
        if re.match(r"[a-z]+:|//", ref):
            continue
        n += 1
        if not (page.parent / ref).exists():
            errors.append(f"{page}: missing {ref}")
for js in sorted(Path("web/js").glob("*.js")):
    for ref in re.findall(r"""from\s+["'](\.[^"']+)["']""", js.read_text()):
        n += 1
        if not (js.parent / ref).exists():
            errors.append(f"{js}: imports missing {ref}")
docs = [Path("README.md"), Path("CLAUDE.md"), *Path("docs").glob("*.md"), *Path("essays").glob("*.md")]
for doc in docs:
    text = re.sub(r"```.*?```", "", doc.read_text(), flags=re.S)
    for ref in re.findall(r"\]\(([^)\s]+)\)", text):
        if re.match(r"[a-z]+:", ref) or ref.startswith("#"):
            continue
        n += 1
        if not (doc.parent / ref.split("#")[0]).exists():
            errors.append(f"{doc}: broken link {ref}")
if errors:
    raise SystemExit("\n".join(errors))
print(f"{n} local references resolve")
PY
}

# Building twice from the same sources gives byte-identical output (no timestamps, no set order).
tree_hash() { find web/data web/essays -type f -print0 | sort -z | xargs -0 shasum -a 256; }
check_reproducible() {
    tree_hash > "$LOG_DIR/build1.sha" || return 1
    "$PY" scripts/build_all.py > /dev/null || return 1
    tree_hash > "$LOG_DIR/build2.sha" || return 1
    diff "$LOG_DIR/build1.sha" "$LOG_DIR/build2.sha" || return 1
    echo "$(wc -l < "$LOG_DIR/build1.sha" | tr -d ' ') generated files identical across two builds"
}

run_step python  check_python
run_step pins    check_pins
run_step secrets check_secrets
run_step shell   check_shell
run_step compile check_compile
run_step js      check_js
run_step links   check_links
if [ "$FETCH" -eq 1 ]; then run_step fetch make fetch; else skip_step fetch "pass --fetch (network)"; fi
if [ "$FETCH" -eq 1 ]; then run_step text-links "$PY" scripts/fetch_texts.py --check-links
else skip_step text-links "pass --fetch (network)"; fi
if [ "$QUICK" -eq 1 ]; then
    skip_step build "--quick"
    skip_step reproducible "--quick"
else
    run_step build make data
    run_step reproducible check_reproducible
fi
run_step unit make test

GATE="$HOME/dev/dotfiles/security/gate.sh"
if [ "$CI_MODE" -eq 1 ]; then skip_step gate "--ci (CI runs the gate in its security job)"
elif [ ! -x "$GATE" ]; then skip_step gate "security gate not installed"
else run_step gate "$GATE" scan-tree; fi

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
