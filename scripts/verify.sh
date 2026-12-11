#!/usr/bin/env bash
# Check the whole kit: shell syntax, Python syntax, unit tests, MCP tests, shellcheck (if present),
# JSON/TOML/SVG validity and a privacy scan.
#
# Usage: scripts/verify.sh [--privacy-pattern-file FILE]
#   The privacy scan looks for personal names, host names and private IP ranges that must never
#   be in the repo. Put your own words (one regex) in a file and pass it, or set
#   AI_KIT_PRIVACY_PATTERN, or keep it in ~/.config/ai-workspace-kit/privacy-patterns. Without
#   one, only private IP ranges are checked. Never commit your personal pattern.
set -euo pipefail

kit=$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)
cd "$kit"
failures=0
pattern_file=""
if [ "${1:-}" = "--privacy-pattern-file" ]; then
  pattern_file=$2
fi

pass() { printf 'PASS  %s\n' "$*"; }
fail() {
  printf 'FAIL  %s\n' "$*"
  failures=$((failures + 1))
}
skip() { printf 'SKIP  %s\n' "$*"; }

# Files tracked or new, without the local virtualenv and caches.
list_files() {
  find . -type f -not -path './.git/*' -not -path '*/.venv/*' -not -path '*/__pycache__/*' \
    -not -path '*/.pytest_cache/*' "$@"
}

is_python() { head -n 1 "$1" | grep -q '^#!.*python'; }
is_shell() { head -n 1 "$1" | grep -qE '^#!.*(ba)?sh'; }

check_shell_syntax() {
  local file bad=0
  while IFS= read -r file; do
    if [[ "$file" == *.sh ]] || is_shell "$file"; then
      bash -n "$file" || { echo "  $file"; bad=1; }
    fi
  done < <(list_files)
  if [ "$bad" -eq 0 ]; then
    pass "bash -n on every shell script"
  else
    fail "bash -n"
  fi
}

check_python_syntax() {
  local file bad=0
  while IFS= read -r file; do
    if [[ "$file" == *.py ]] || is_python "$file"; then
      python3 - "$file" <<'PY' || { echo "  $file"; bad=1; }
import sys
source = open(sys.argv[1], encoding="utf-8").read()
compile(source, sys.argv[1], "exec")
PY
    fi
  done < <(list_files)
  if [ "$bad" -eq 0 ]; then
    pass "Python compiles (every .py and python-shebang script)"
  else
    fail "Python syntax"
  fi
}

run_unit_tests() {
  local folder
  for folder in skills/*/scripts scripts tools/*/tests; do
    ls "$folder"/test_*.py >/dev/null 2>&1 || continue
    if python3 -m unittest discover -s "$folder" -p 'test_*.py' >/tmp/ai-kit-verify.$$ 2>&1; then
      pass "unit tests: $folder ($(grep -Eo 'Ran [0-9]+ tests?' /tmp/ai-kit-verify.$$))"
    else
      tail -n 20 /tmp/ai-kit-verify.$$
      fail "unit tests: $folder"
    fi
    rm -f /tmp/ai-kit-verify.$$
  done
  find skills scripts tools -name __pycache__ -type d -prune -exec rm -rf {} +
}

run_mcp_tests() {
  if ! command -v uv >/dev/null 2>&1; then
    skip "MCP tests (uv not installed)"
    return 0
  fi
  # Run in a throwaway uv environment (no .venv, no uv.lock, no caches left in the repo).
  # Keep these versions in step with mcp/team-board/pyproject.toml.
  local out
  if out=$(cd mcp/team-board && PYTHONDONTWRITEBYTECODE=1 \
    uv run --quiet --no-project --isolated --with 'mcp>=1.2,<2' --with pytest \
    pytest -q -p no:cacheprovider 2>&1); then
    pass "MCP tests: $(printf '%s\n' "$out" | tail -n 1)"
  else
    printf '%s\n' "$out" | tail -n 20
    fail "MCP tests"
  fi
  # The end-to-end test starts the server as its own process, which writes bytecode.
  find mcp -name __pycache__ -type d -prune -exec rm -rf {} +
}

run_shellcheck() {
  local files=()
  local file
  while IFS= read -r file; do
    if [[ "$file" == *.sh ]] || is_shell "$file"; then
      files+=("$file")
    fi
  done < <(list_files)
  if command -v shellcheck >/dev/null 2>&1; then
    if shellcheck -x "${files[@]}"; then
      pass "shellcheck (${#files[@]} files)"
    else
      fail "shellcheck"
    fi
  else
    skip "shellcheck not installed"
  fi
}

check_data_files() {
  local file bad=0
  while IFS= read -r file; do
    python3 -m json.tool "$file" >/dev/null || { echo "  $file"; bad=1; }
  done < <(list_files -name '*.json')
  while IFS= read -r file; do
    python3 -c 'import sys, tomllib; tomllib.load(open(sys.argv[1], "rb"))' "$file" 2>/dev/null ||
      python3 -c 'import sys; sys.exit(sys.version_info >= (3, 11))' ||
      { echo "  $file"; bad=1; }
  done < <(list_files -name '*.toml')
  if [ "$bad" -eq 0 ]; then
    pass "JSON and TOML files parse"
  else
    fail "JSON/TOML"
  fi
}

check_svg() {
  local svgs=()
  local file
  while IFS= read -r file; do svgs+=("$file"); done < <(list_files -name '*.svg')
  if [ "${#svgs[@]}" -eq 0 ]; then
    skip "no SVG files yet"
  elif ! command -v xmllint >/dev/null 2>&1; then
    skip "xmllint not installed"
  else
    if xmllint --noout "${svgs[@]}"; then
      pass "SVG well-formed (${#svgs[@]} files)"
    else
      fail "xmllint"
    fi
  fi
}

privacy_scan() {
  local pattern
  if [ -n "$pattern_file" ]; then
    pattern=$(cat "$pattern_file")
  elif [ -n "${AI_KIT_PRIVACY_PATTERN:-}" ]; then
    pattern=$AI_KIT_PRIVACY_PATTERN
  else
    # Generic default: private IP ranges only. Put your own names/hosts in
    # ~/.config/ai-workspace-kit/privacy-patterns (one ERE, kept outside the repo).
    local user_file="$HOME/.config/ai-workspace-kit/privacy-patterns"
    if [ -f "$user_file" ]; then
      pattern=$(cat "$user_file")
    else
      pattern='192\.168\.[0-9]+\.[0-9]+|100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.[0-9]+\.[0-9]+'
    fi
  fi
  local hits
  hits=$(grep -rniE "$pattern" . --exclude-dir=.git --exclude-dir=.venv --exclude-dir=__pycache__ --exclude-dir=.pytest_cache || true)
  if [ -z "$hits" ]; then
    pass "privacy scan: no personal names, hosts or private IPs"
  else
    printf '%s\n' "$hits" | head -n 20
    fail "privacy scan"
  fi
  # Real home paths; placeholders such as /home/you or /Users/YOU are fine.
  local home_paths
  home_paths=$(grep -rnE '/(home|Users)/[A-Za-z][A-Za-z0-9._-]*' . --exclude-dir=.git --exclude-dir=.venv \
    --exclude-dir=.pytest_cache --exclude-dir=__pycache__ |
    grep -vE '/(home|Users)/(you|YOU|user|USER|me|example|runner)\b' || true)
  if [ -n "$home_paths" ]; then
    printf '%s\n' "$home_paths" | head -n 10
    fail "absolute home paths found (use \$HOME or ~)"
  else
    pass "no absolute home paths"
  fi
}

check_shell_syntax
check_python_syntax
run_unit_tests
run_mcp_tests
run_shellcheck
check_data_files
check_svg
privacy_scan

if [ "$failures" -eq 0 ]; then
  echo "ALL CHECKS PASSED"
else
  echo "$failures CHECK(S) FAILED"
  exit 1
fi
