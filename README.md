# 💪 Push-Up Challenge Tracker

A tiny, no-guilt **logger + nagger** for [The Push-Up Challenge](https://www.thepushupchallenge.com.au)
— driven by your AI coding assistant (Claude Code or Codex).

It does two things:

1. **Logs** your daily reps and keeps a running scoreboard.
2. **Nags** you (gently, optionally) to do a set during the day.

That's it. It **does not touch the official website** — you still bank your reps there
yourself. This is just your private logging + automated nudging, so it works even if you
forget to update the site.

> Philosophy: the daily number is a **minimum**, not a stick. The real goal is to
> overachieve toward a comfy max *when it feels good* — and skipping is always fine.

Counting curls or squats instead of push-ups? Set `"exercise"` in `config.json`.

## Install

```bash
git clone https://github.com/jernejk/pushup-challenge-tracker.git
cd pushup-challenge-tracker
./install.sh
```

That copies:
- `tracker.py` → `~/.config/pushup-challenge/` (your data lives here too)
- Claude Code skills → `~/.claude/skills/{pushup-log,pushup-setup}`
- Codex prompts → `~/.codex/prompts/{pushup-log,pushup-setup}.md`

Re-run `./install.sh` after a `git pull` to update. Requires Python 3 (standard library only).

## Set up your challenge

Run **`/pushup-setup`** in Claude Code or Codex — it asks whether you're doing the **half**
or **full** challenge and explains what that means, then writes your config.

Or do it directly:

```bash
python3 ~/.config/pushup-challenge/tracker.py --init --challenge half   # or: full
# options: --total 1654  --start 2026-06-03  --end 2026-06-26  --exercise push-ups
```

- **Half** challenge → default total ≈ **1,654** reps
- **Full** challenge → default total ≈ **3,249** reps

These totals are rough defaults — check your own challenge page and pass `--total N` for
your exact number. The total only sets the **minimum daily pace** the tracker nudges
toward; it's a floor, not a stick.

## Daily use

| You want to… | Claude / Codex | Or directly |
|---|---|---|
| Log a set | `/pushup-log 20` (or "I did 20 push-ups") | `tracker.py --log 20` |
| Log a skip/rest | `/pushup-log skip` | `tracker.py --log 0` |
| Check standing | `/pushup-log` (no number) | `tracker.py --status` |

The scoreboard is rebuilt at `~/.config/pushup-challenge/progress.md` on every log.

## Automatic nagging

### Claude Code (full support)
Add the Stop-hook snippet from [`hooks/README.md`](hooks/README.md) to your
`~/.claude/settings.json`. Claude will then gently ask you to log a set during the day —
only on weekdays inside your window (9am–6pm by default), throttled, and never once you've
hit the day's max. All tunable in `config.json` under `"nag"`.

### Codex
Codex has no turn-end hook, so there's no automatic nag — just log manually with
`/pushup-log`. The `AGENTS.md` in this repo teaches any agent the no-guilt tone and commands.

## Configuration (`~/.config/pushup-challenge/config.json`)

```jsonc
{
  "exercise": "push-ups",
  "challenge": "half",
  "total_target": 1654,
  "start_date": "2026-06-03",
  "end_date": "2026-06-26",
  "min_per_day": null,   // null = use the computed daily pace
  "max_per_day": null,   // null = 2× the daily minimum (the comfy ceiling)
  "nag": {
    "window_start": 9, "window_end": 18, "weekdays_only": true,
    "gap_below_min": 60, "gap_after_min": 150
  }
}
```

## Where your data lives

By default everything (config + log + scoreboard) lives in
`~/.config/pushup-challenge/`. The tracker resolves its data folder in this order:

1. `$PUSHUP_DIR` if set — explicit override.
2. **Repo-local** — a `config.json` sitting next to `tracker.py` (run `--init --local`
   from a clone to keep your data inside the repo; it's gitignored).
3. **XDG default** — `${XDG_CONFIG_HOME:-~/.config}/pushup-challenge/`.

## Security 🛡️ (overkill edition)

It's a stdlib-only script that appends numbers to a file you own, so... naturally it
ships with four scanners. Run the full local sweep:

```bash
bash scripts/security/scan.sh      # Trivy + OSV-Scanner + Gitleaks + Bandit
```

Each tool is optional and skipped if not installed. Make it a pre-push gate:

```bash
git config core.hooksPath .githooks
```

CI runs Trivy, Gitleaks, Bandit, and CodeQL on every push/PR and weekly
(`.github/workflows/security.yml`), with results in the repo's Security tab. See
[`SECURITY.md`](SECURITY.md).

## Fixing a mistake

Edit `~/.config/pushup-challenge/log.jsonl` (one JSON object per line), then rebuild:

```bash
python3 ~/.config/pushup-challenge/tracker.py --render
```

## Uninstall

```bash
rm -rf ~/.config/pushup-challenge ~/.claude/skills/pushup-log ~/.claude/skills/pushup-setup \
       ~/.codex/prompts/pushup-log.md ~/.codex/prompts/pushup-setup.md
```
…and remove the Stop-hook block from `~/.claude/settings.json` if you added it.

## License

MIT — see [LICENSE](LICENSE). Made for fun; do good with it. 🙂
