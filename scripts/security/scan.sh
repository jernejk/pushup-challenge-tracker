#!/usr/bin/env bash
# Overkill local security scan for a tiny stdlib-only Python project. 😄
#
#   • Trivy      — vulns, secrets, misconfig, licenses (filesystem scan)
#   • OSV-Scanner — known vulnerabilities from source
#   • Gitleaks   — secrets in the working tree + git history
#   • Bandit     — Python static analysis (SAST) on tracker.py
#
# Every tool is OPTIONAL: if it isn't installed we print how to get it and skip,
# so this never blocks someone who just wants to log push-ups. Exits non-zero
# only if an installed tool actually finds something.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

fail=0
have() { command -v "$1" >/dev/null 2>&1; }
rule() { printf '\n\033[1m▶ %s\033[0m\n' "$1"; }

rule "Trivy — vulns, secrets, misconfig, licenses"
if have trivy; then
  trivy fs --scanners vuln,secret,misconfig,license \
    --severity HIGH,CRITICAL --exit-code 1 --no-progress . || fail=1
else
  echo "  skip — install: brew install trivy"
fi

rule "OSV-Scanner — known vulnerabilities"
if have osv-scanner; then
  osv-scanner scan source -r .
  rc=$?
  # 0 = clean, 1 = vulns found, 128 = no package manifests (nothing to scan here)
  if [ "$rc" = 128 ]; then
    echo "  (no dependency manifests — nothing for OSV to scan)"
  elif [ "$rc" != 0 ]; then
    fail=1
  fi
else
  echo "  skip — install: brew install osv-scanner"
fi

rule "Gitleaks — secret detection (tree + history)"
if have gitleaks; then
  gitleaks detect --no-banner --redact || fail=1
else
  echo "  skip — install: brew install gitleaks"
fi

rule "Bandit — Python static analysis"
if have bandit; then
  bandit -q -r tracker.py || fail=1
elif have pipx; then
  pipx run bandit -q -r tracker.py || fail=1
else
  echo "  skip — install: pipx install bandit  (or: pip install bandit)"
fi

echo
if [ "$fail" = 0 ]; then
  echo "✅ Security scans passed (or were skipped). Stay overkill-safe out there."
else
  echo "❌ Security findings above — review before pushing."
fi
exit "$fail"
