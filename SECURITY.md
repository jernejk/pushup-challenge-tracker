# Security Policy

This is a tiny, local, dependency-free Python tool that logs push-ups. The attack
surface is roughly "your own JSON files." But you asked for overkill, so here we are. 🛡️

## What it does and doesn't touch

- **Local only.** It reads/writes config + logs in `~/.config/pushup-challenge/` (or a
  repo-local / `$PUSHUP_DIR` folder). No network calls. No telemetry.
- **It never contacts the official challenge website** — no credentials, no scraping,
  no submitting. You bank your reps there yourself.
- **No third-party runtime dependencies** — Python standard library only.

## Scanning

Run the full local sweep before pushing:

```bash
bash scripts/security/scan.sh
```

It runs (each optional, skipped if not installed — the script never errors just
because a tool is missing):

| Tool | Catches |
|------|---------|
| [Trivy](https://aquasecurity.github.io/trivy/) | vulns, secrets, misconfigurations, license issues |
| [Gitleaks](https://github.com/gitleaks/gitleaks) | secrets in the tree + git history |
| [Bandit](https://bandit.readthedocs.io/) | Python static-analysis issues |

(There are no third-party dependencies, so a dependency/lockfile scanner like
OSV-Scanner would have nothing to look at — it's deliberately not included.)

Enable it as a pre-push gate:

```bash
git config core.hooksPath .githooks
```

CI runs Trivy, Gitleaks, Bandit, and CodeQL on every push/PR and weekly — see
`.github/workflows/security.yml`. Results land in the repo's **Security** tab.

## Reporting a vulnerability

Open a GitHub issue, or for anything sensitive, contact the maintainer privately.
Given the scope ("it appends numbers to a file you own"), please right-size expectations —
but genuine reports are very welcome.
