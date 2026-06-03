# AGENTS.md — Push-Up Challenge tracker

Guidance for any AI agent (Claude Code, Codex, etc.) helping someone use this kit.

## What this is

A personal logger + gentle nagger for [The Push-Up Challenge](https://www.thepushupchallenge.com.au)
(or any rep-based challenge). It tracks daily reps, shows a scoreboard, and — in Claude
Code — can nudge the user to do a set during the day.

**It does NOT touch the official website.** It never submits, banks, or scrapes the
user's challenge account. The user logs their reps on the official site themselves; this
tool is just their private logging + automated nagging. Never imply it syncs to the site.

## The tone that matters

This is a no-guilt tool. Internalize it:

- The daily number is a **minimum/floor**, not a quota. The real goal is to overachieve
  toward a comfy maximum *when it feels good*.
- **Skipping is always fine.** Never guilt-trip, never imply failure. If someone is
  behind, frame it warmly ("no stress, top up whenever").
- Celebrate effort and overachievement. Keep it light and encouraging.

## The tool

`python3 ~/.config/pushup-challenge/tracker.py` (data + config live in that folder; override
with `$PUSHUP_DIR`).

| Mode | What it does |
|------|--------------|
| `--init --challenge {half\|full} [--total N --start DATE --end DATE --exercise NAME --force]` | Write `config.json`. |
| `--log N [--note "..."]` | Record N reps now (0 = rest/skip). Rebuilds `progress.md`, prints standing. |
| `--status` | Print current standing. |
| `--render` | Rebuild `progress.md` from the log. |
| `--hook` | Claude Code Stop-hook gate (gentle nag). Reads hook JSON on stdin. |

## How to help

- **Setup** (`pushup-setup` skill / `/pushup-setup`): ask whether they're doing the
  **half** (~1,654 reps) or **full** (~3,249 reps) challenge, tell them what that means
  (it only sets the *minimum pace*; it's a floor, not a stick), then run `--init`. Defaults:
  start = today, end = +23 days. The totals are rough — let them override with their exact
  number from the site.
- **Logging** (`pushup-log` skill / `/pushup-log`): parse a rep count ("20", "10 x 3" → 30,
  "skip" → 0), run `--log`, relay the standing. No number → `--status` only.
- **Nagging**: handled by the `--hook` mode wired into Claude Code's Stop hook
  (see `hooks/README.md`). When it fires, ask for a set, log it, relay the standing.

## Configurable bits worth knowing

- **Exercise** is not hard-coded to push-ups — `config.json`'s `"exercise"` (set via
  `install.sh --exercise`, `--init --exercise`, or by editing the file) drives all the
  copy. Use whatever the user is actually counting (sit-ups, dumbbell curls, …).
- **Completion actions** — after every `--log`, the tracker fires optional automation
  from `config.json` `"actions"`: a shell `command` (event JSON on stdin + `PUSHUP_*`
  env vars) and/or a `webhook_url` (event JSON POSTed). The event carries edge-crossing
  flags `hit_today_min` / `hit_today_max` / `challenge_complete` that are true only on
  the log that just crossed the line. This is the user's seam for custom automation;
  failures there never break logging. See `examples/on-log.sh`.

## Data files (in `~/.config/pushup-challenge/`)

- `config.json` — challenge settings (gitignored; user-specific).
- `log.jsonl` — one `{"ts","date","reps","note"}` per line. To fix a mistake, edit this
  then run `--render`.
- `state.json` — nag throttle (`last_asked`).
- `progress.md` — generated scoreboard.
