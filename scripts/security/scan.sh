#!/usr/bin/env bash
# Overkill local security scan for a tiny stdlib-only Python project. 😄
#
#   • Trivy    — vulns, secrets, misconfig, licenses (filesystem scan)
#   • Gitleaks — secrets in the working tree + git history
#   • Bandit   — Python static analysis (SAST) on tracker.py
#
# Every tool is OPTIONAL: if it isn't installed we print how to get it and skip,
# so this NEVER blocks or errors for someone who just wants to log push-ups.
# Exits non-zero only if an installed tool actually finds something.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

fail=0
ran=0
have() { command -v "$1" >/dev/null 2>&1; }
rule() { printf '\n\033[1m▶ %s\033[0m\n' "$1"; }

rule "Trivy — vulns, secrets, misconfig, licenses"
if have trivy; then
  ran=$((ran + 1))
  trivy fs --scanners vuln,secret,misconfig,license \
    --severity HIGH,CRITICAL --exit-code 1 --no-progress . || fail=1
else
  echo "  skip — not installed (brew install trivy)"
fi

rule "Gitleaks — secret detection (tree + history)"
if have gitleaks; then
  ran=$((ran + 1))
  gitleaks detect --no-banner --redact || fail=1
else
  echo "  skip — not installed (brew install gitleaks)"
fi

rule "Bandit — Python static analysis"
if have bandit; then
  ran=$((ran + 1)); bandit -q -r tracker.py || fail=1
elif have pipx; then
  ran=$((ran + 1)); pipx run bandit -q -r tracker.py || fail=1
else
  echo "  skip — not installed (pipx install bandit / pip install bandit)"
fi

echo
if [ "$ran" = 0 ]; then
  echo "ℹ️  No scanners installed — nothing to run. (Totally fine; they're optional.)"
elif [ "$fail" = 0 ]; then
  echo "✅ Security scans passed. Stay overkill-safe out there."
else
  echo "❌ Security findings above — review before pushing."
fi
exit "$fail"
