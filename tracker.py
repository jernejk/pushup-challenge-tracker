#!/usr/bin/env python3
"""Push-Up Challenge tracker — a no-guilt logger + gentle nagger.

For The Push-Up Challenge (https://www.thepushupchallenge.com.au) and friends.
Logs your daily reps and (optionally, via a Claude Code hook) nudges you during
the day to keep moving toward your goal.

It does NOT touch the official website — you still bank your reps there yourself.
This is just your personal logging + automated nagging. You can swap the exercise
(push-ups, curls, squats…) in config.json; the math is the same.

Philosophy: the daily number is a *minimum*, not a stick. The real goal is to
overachieve toward a comfy max when it feels good — and skipping is always fine.

Modes:
  --init            Write config.json. Flags: --challenge {half|full}, --total N,
                    --start YYYY-MM-DD, --end YYYY-MM-DD, --exercise NAME, --force.
  --log N [--note]  Record N reps now (0 == rest/skip). Re-renders progress.md.
  --status          Print where you stand.
  --render          Rebuild progress.md from the log.
  --hook            Claude Code Stop-hook gate. Reads hook JSON on stdin and, inside
                    your nag window, emits a "block" decision so the assistant asks
                    you to log a set before ending its turn.

Data lives next to this script (override the folder with $PUSHUP_DIR):
  config.json   your settings        log.jsonl   one {"ts","date","reps","note"}/line
  state.json    {"last_asked": ISO}  progress.md human-readable scoreboard
"""
import sys, os, json, math, datetime, argparse, subprocess, urllib.request  # nosec B404 - subprocess only runs the user's own opt-in action command

def _script_dir():
    return os.path.dirname(os.path.abspath(__file__))


def _xdg_dir():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "pushup-challenge")


def data_dir():
    """Where config/log/state/progress live. Resolution order:
      1. $PUSHUP_DIR if set (explicit override)
      2. repo-local: a config.json sitting next to this script
      3. XDG default: ${XDG_CONFIG_HOME:-~/.config}/pushup-challenge
    """
    env = os.environ.get("PUSHUP_DIR")
    if env:
        return os.path.expanduser(env)
    if os.path.exists(os.path.join(_script_dir(), "config.json")):
        return _script_dir()
    return _xdg_dir()


# Populated by use_dir() at startup.
HERE = CONFIG = STATE = LOG = PROGRESS = None


def use_dir(d):
    global HERE, CONFIG, STATE, LOG, PROGRESS
    HERE = d
    CONFIG = os.path.join(d, "config.json")
    STATE = os.path.join(d, "state.json")
    LOG = os.path.join(d, "log.jsonl")
    PROGRESS = os.path.join(d, "progress.md")

# Default whole-challenge rep totals. These are rough — check your own challenge
# page and override with --total. (The site sets the number from a sobering stat.)
CHALLENGE_TOTALS = {"half": 1654, "full": 3249}

DEFAULTS = {
    "exercise": "push-ups",
    "challenge": "full",
    "total_target": CHALLENGE_TOTALS["full"],
    "start_date": None,          # set at --init
    "end_date": None,            # set at --init
    "min_per_day": None,         # null -> use the daily pace
    "max_per_day": None,         # null -> 2x the daily pace (the comfy ceiling)
    "nag": {
        "window_start": 9,       # only nag between these local hours …
        "window_end": 18,        # … (end exclusive)
        "weekdays_only": True,   # don't nag on weekends
        "gap_below_min": 60,     # minutes between nags before the daily min is met
        "gap_after_min": 150,    # gentler cadence once you're banking extra
    },
    # Optional automation fired after every successful --log. Both are off by
    # default; this is the extension point for "do something when I log / finish".
    "actions": {
        "command": None,         # shell command; gets the event JSON on stdin + PUSHUP_* env vars
        "webhook_url": None,     # http(s) URL; the event JSON is POSTed to it
        "webhook_timeout": 5,    # seconds
    },
}


def now():
    return datetime.datetime.now()


def load_config():
    try:
        with open(CONFIG) as f:
            cfg = json.load(f)
    except Exception:
        return None
    merged = dict(DEFAULTS)
    nested = ("nag", "actions")
    merged.update({k: v for k, v in cfg.items() if k not in nested})
    for key in nested:
        sub = dict(DEFAULTS[key])
        sub.update(cfg.get(key, {}) or {})
        merged[key] = sub
    return merged


def read_log():
    rows = []
    if os.path.exists(LOG):
        with open(LOG) as f:
            for line in f:
                line = line.strip()
                if line:
                    # Skip a malformed log line and keep going.
                    try:
                        rows.append(json.loads(line))
                    except Exception:  # nosec B110
                        pass
    return rows


def achieved_by_date(rows):
    d = {}
    for r in rows:
        d[r["date"]] = d.get(r["date"], 0) + int(r.get("reps", 0))
    return d


def load_state():
    try:
        with open(STATE) as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(s):
    with open(STATE, "w") as f:
        json.dump(s, f, indent=2)


def days_total(cfg):
    a = datetime.date.fromisoformat(cfg["start_date"])
    b = datetime.date.fromisoformat(cfg["end_date"])
    return max(1, (b - a).days + 1)


def pace(cfg):
    """Even daily minimum to finish on time."""
    return max(1, math.ceil(cfg["total_target"] / days_total(cfg)))


def daily_min(cfg):
    return cfg["min_per_day"] or pace(cfg)


def daily_max(cfg):
    return cfg["max_per_day"] or daily_min(cfg) * 2


def elapsed_days(cfg, as_of):
    a = datetime.date.fromisoformat(cfg["start_date"])
    b = datetime.date.fromisoformat(cfg["end_date"])
    d = datetime.date.fromisoformat(as_of)
    d = min(max(d, a), b)
    return (d - a).days + 1


def standing(cfg, rows, as_of=None):
    as_of = as_of or now().strftime("%Y-%m-%d")
    ach = achieved_by_date(rows)
    p = pace(cfg)
    elapsed = elapsed_days(cfg, as_of)
    cum_target = min(cfg["total_target"], p * elapsed)
    cum_done = sum(v for d, v in ach.items() if d <= as_of)
    total_days = days_total(cfg)
    start = datetime.date.fromisoformat(cfg["start_date"])
    end = datetime.date.fromisoformat(cfg["end_date"])
    today = datetime.date.fromisoformat(as_of)
    days_left = max(0, (end - max(start, today)).days + (1 if today <= end else 0))
    return {
        "as_of": as_of,
        "day": elapsed,
        "total_days": total_days,
        "today_min": daily_min(cfg),
        "today_max": daily_max(cfg),
        "today_done": ach.get(as_of, 0),
        "cum_target": cum_target,
        "cum_done": cum_done,
        "grand_total": cfg["total_target"],
        "buffer": cum_done - cum_target,
        "remaining": max(0, cfg["total_target"] - cum_done),
        "days_left": days_left,
    }


def fmt_standing(cfg, s):
    ex = cfg["exercise"]
    done = s["today_done"]
    floor, ceil_ = s["today_min"], s["today_max"]
    lines = [
        "{} Challenge — Day {} of {} ({})".format(
            ex.title(), s["day"], s["total_days"], s["as_of"]),
        "  Today:   {} {} done".format(done, ex),
    ]
    if done >= ceil_:
        tag = "🔥 comfy-max hit — legend, rest up"
    elif done >= floor:
        tag = "✅ minimum done — banking extra toward {}".format(ceil_)
    else:
        tag = "{} to clear today's {} minimum (then push toward {} if it feels good)".format(
            floor - done, floor, ceil_)
    lines.append("  Goal:    {} min → {} comfy-max".format(floor, ceil_))
    lines.append("  Status:  " + tag)
    lines.append("  Overall: {} / {} done ({} to go, {} days left)".format(
        s["cum_done"], s["grand_total"], s["remaining"], s["days_left"]))
    b = s["buffer"]
    if b > 0:
        lines.append("  Pace:    +{} ahead of schedule 💪".format(b))
    elif b == 0:
        lines.append("  Pace:    right on schedule")
    else:
        lines.append("  Pace:    {} behind — no stress, top up whenever".format(-b))
    return "\n".join(lines)


def current_gap(cfg, s):
    """Minutes to wait between nags, or None if done for the day (stop nagging)."""
    if s["today_done"] >= s["today_max"]:
        return None
    nag = cfg["nag"]
    return nag["gap_after_min"] if s["today_done"] >= s["today_min"] else nag["gap_below_min"]


def render(cfg):
    rows = read_log()
    ach = achieved_by_date(rows)
    today = now().strftime("%Y-%m-%d")
    s = standing(cfg, rows, today)
    ex = cfg["exercise"]
    out = [
        "# {} Challenge — Tracker\n".format(ex.title()),
        "Logging {} for The Push-Up Challenge. The daily number is the *minimum*; "
        "the real goal is to overachieve toward the comfy-max when it feels good — "
        "never with guilt. This tool does not touch the official website; bank your "
        "reps there yourself.\n".format(ex),
        "_Challenge: {} · total {} · {} → {} · pace ~{}/day_\n".format(
            cfg["challenge"], cfg["total_target"], cfg["start_date"], cfg["end_date"], pace(cfg)),
        "_Updated {}_\n".format(now().strftime("%Y-%m-%d %H:%M")),
        "## Standing\n", "```", fmt_standing(cfg, s), "```\n",
        "## Session log\n", "| When | Reps | Note |", "|------|-----:|------|",
    ]
    for r in rows:
        out.append("| {} | {} | {} |".format(
            r["ts"].replace("T", " "), r["reps"], r.get("note", "")))
    with open(PROGRESS, "w") as f:
        f.write("\n".join(out) + "\n")


def build_event(cfg, reps, note):
    """A JSON-able snapshot of what just happened, for webhooks / commands."""
    rows = read_log()
    today = now().strftime("%Y-%m-%d")
    s = standing(cfg, rows, today)
    prev_today = s["today_done"] - reps
    prev_cum = s["cum_done"] - reps
    return {
        "event": "log",
        "exercise": cfg["exercise"],
        "reps": reps,
        "note": note,
        "date": today,
        "ts": now().isoformat(timespec="seconds"),
        "today_done": s["today_done"],
        "today_min": s["today_min"],
        "today_max": s["today_max"],
        "cum_done": s["cum_done"],
        "grand_total": s["grand_total"],
        "remaining": s["remaining"],
        "days_left": s["days_left"],
        "buffer": s["buffer"],
        # Edge-crossing flags so a handler can act only on the moment it matters.
        "hit_today_min": prev_today < s["today_min"] <= s["today_done"],
        "hit_today_max": prev_today < s["today_max"] <= s["today_done"],
        "challenge_complete": prev_cum < s["grand_total"] <= s["cum_done"],
    }


def _run_webhook(url, payload, timeout):
    if not str(url).lower().startswith(("http://", "https://")):
        sys.stderr.write("  ↳ action: webhook_url must be http(s) — skipped\n")
        return
    try:
        req = urllib.request.Request(
            url, data=payload.encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec B310 - scheme checked above
            resp.read(1)
        print("  ↳ webhook fired")
    except Exception as e:
        sys.stderr.write("  ↳ action: webhook failed: {}\n".format(e))


def _run_command(cmd, payload, event):
    env = dict(os.environ)
    for k, v in event.items():
        env["PUSHUP_" + k.upper()] = str(v)
    # Local paths for the command only (kept OUT of the webhook payload) — handy for
    # e.g. mirroring the log somewhere: cp "$PUSHUP_LOG" /some/dest/
    env["PUSHUP_DIR"] = HERE or ""
    env["PUSHUP_LOG"] = LOG or ""
    try:
        # User-configured command from their own config; event JSON on stdin,
        # fields also exposed as PUSHUP_* env vars.
        subprocess.run(cmd, shell=True, input=payload, text=True,  # nosec B602 - intentional: user's own opt-in command
                       env=env, timeout=60, check=False)
        print("  ↳ ran completion command")
    except Exception as e:
        sys.stderr.write("  ↳ action: command failed: {}\n".format(e))


def fire_actions(cfg, event):
    """Best-effort post-log automation. Never raises — logging must not depend on it."""
    actions = cfg.get("actions") or {}
    payload = json.dumps(event)
    if actions.get("webhook_url"):
        _run_webhook(actions["webhook_url"], payload, actions.get("webhook_timeout", 5))
    if actions.get("command"):
        _run_command(actions["command"], payload, event)


def do_init(args):
    if os.path.exists(CONFIG) and not args.force:
        print("config.json already exists — pass --force to overwrite.")
        return 1
    cfg = dict(DEFAULTS)
    cfg["nag"] = dict(DEFAULTS["nag"])
    cfg["challenge"] = args.challenge
    cfg["total_target"] = args.total or CHALLENGE_TOTALS[args.challenge]
    # Exercise: --exercise flag wins, else an install-time default (defaults.json
    # written by install.sh --exercise), else the built-in "push-ups".
    default_exercise = None
    # No defaults.json (or unreadable) just means "fall back to push-ups".
    try:
        with open(os.path.join(HERE, "defaults.json")) as f:
            default_exercise = json.load(f).get("exercise")
    except Exception:  # nosec B110
        pass
    cfg["exercise"] = args.exercise or default_exercise or DEFAULTS["exercise"]
    today = datetime.date.today()
    cfg["start_date"] = args.start or today.isoformat()
    if args.end:
        cfg["end_date"] = args.end
    else:
        cfg["end_date"] = (datetime.date.fromisoformat(cfg["start_date"]) +
                           datetime.timedelta(days=23)).isoformat()
    with open(CONFIG, "w") as f:
        json.dump(cfg, f, indent=2)
    p = pace(cfg)
    print("Wrote {}".format(CONFIG))
    print("  {} challenge: {} {} over {} days ({} → {})".format(
        cfg["challenge"], cfg["total_target"], cfg["exercise"],
        days_total(cfg), cfg["start_date"], cfg["end_date"]))
    print("  That's about {}/day minimum — comfy-max {}.".format(p, daily_max(cfg)))
    print("  Remember: that's the floor. Overachieve when you can, skip guilt-free when you can't.")
    return 0


def do_hook(cfg):
    try:
        payload = json.load(sys.stdin)
    except Exception:
        payload = {}
    if payload.get("stop_hook_active"):
        return 0
    n = now()
    nag = cfg["nag"]
    if nag["weekdays_only"] and n.weekday() > 4:
        return 0
    if not (nag["window_start"] <= n.hour < nag["window_end"]):
        return 0
    today = n.strftime("%Y-%m-%d")
    if today < cfg["start_date"] or today > cfg["end_date"]:
        return 0
    rows = read_log()
    s = standing(cfg, rows, today)
    gap = current_gap(cfg, s)
    if gap is None:
        return 0
    st = load_state()
    last = st.get("last_asked")
    if last:
        # A bad/missing last_asked timestamp shouldn't block a nudge.
        try:
            if (n - datetime.datetime.fromisoformat(last)).total_seconds() / 60.0 < gap:
                return 0
        except Exception:  # nosec B110
            pass
    st["last_asked"] = n.isoformat(timespec="seconds")
    save_state(st)
    ex = cfg["exercise"]
    reason = (
        "{EX} BREAK (The Push-Up Challenge) — a set if you're up for it. BEFORE ending "
        "this turn, use AskUserQuestion to ask how many {ex} now (offer a few quick "
        "options like '10', '20', '30', 'Skip'). Keep it light and encouraging — the "
        "daily number is only the MINIMUM; the real game is overachieving toward the "
        "comfy-max when it feels good. Skip is 100% fine, never guilt-trip. Then log it:\n"
        "  python3 {script} --log <reps>   (0 for Skip)\n"
        "Then relay the standing the script prints. Current standing: {st}"
    ).format(EX=ex.upper(), ex=ex, script=os.path.abspath(__file__),
             st=fmt_standing(cfg, s).replace("\n", " | "))
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


def main():
    ap = argparse.ArgumentParser(description="Push-Up Challenge tracker (logger + nagger).")
    ap.add_argument("--init", action="store_true")
    ap.add_argument("--challenge", choices=["half", "full"], default="full")
    ap.add_argument("--total", type=int, help="override the whole-challenge rep total")
    ap.add_argument("--exercise", help="what you're counting (default push-ups)")
    ap.add_argument("--start", help="start date YYYY-MM-DD (default today)")
    ap.add_argument("--end", help="end date YYYY-MM-DD (default start + 23 days)")
    ap.add_argument("--force", action="store_true", help="overwrite an existing config.json")
    ap.add_argument("--local", action="store_true",
                    help="--init: store config/data next to this script (repo-local) "
                         "instead of ~/.config/pushup-challenge")
    ap.add_argument("--log", type=int, metavar="REPS")
    ap.add_argument("--note", default="")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--hook", action="store_true")
    a = ap.parse_args()

    if a.init:
        if os.environ.get("PUSHUP_DIR"):
            target = os.path.expanduser(os.environ["PUSHUP_DIR"])
        elif a.local:
            target = _script_dir()
        else:
            target = _xdg_dir()
        os.makedirs(target, exist_ok=True)
        use_dir(target)
        return do_init(a)

    use_dir(data_dir())
    cfg = load_config()
    if cfg is None:
        sys.stderr.write(
            "No config.json found. Run:  python3 {} --init --challenge half|full\n".format(
                os.path.abspath(__file__)))
        return 2
    if not cfg.get("start_date") or not cfg.get("end_date"):
        sys.stderr.write("config.json is missing start_date/end_date — re-run --init.\n")
        return 2

    if a.hook:
        return do_hook(cfg)
    if a.log is not None:
        n = now()
        with open(LOG, "a") as f:
            f.write(json.dumps({
                "ts": n.isoformat(timespec="seconds"),
                "date": n.strftime("%Y-%m-%d"),
                "reps": int(a.log), "note": a.note}) + "\n")
        render(cfg)
        fire_actions(cfg, build_event(cfg, int(a.log), a.note))
        print(fmt_standing(cfg, standing(cfg, read_log())))
        return 0
    if a.render:
        render(cfg)
        print("rendered " + PROGRESS)
        return 0
    print(fmt_standing(cfg, standing(cfg, read_log())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
