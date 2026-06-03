# Automatic nagging (Claude Code Stop hook)

Optional. This makes Claude Code gently ask you to log a set during the day — only
inside your nag window, throttled, and never on a finished day. It's the "automated
nagging" half of the kit. (Codex has no equivalent stop-hook, so there you just log
manually with `/pushup-log`.)

## How it works

On every turn-end, Claude runs `tracker.py --hook`. If it's a weekday inside your
window (9am–6pm by default) and enough time has passed since the last nudge, the hook
asks Claude to prompt you for a set before it finishes — then you log it.

All of this is configurable in `~/.config/pushup-challenge/config.json` under `"nag"`
(window hours, weekday-only, gap minutes). Set the window to nothing or delete the hook
to stop nagging entirely.

## Install

Add this to your **global** Claude Code settings at `~/.claude/settings.json` (merge it
into any existing `"hooks"` block — don't clobber other hooks):

```json
{
  "hooks": {
    "Stop": [
      {
        "matcher": "",
        "hooks": [
          { "type": "command", "command": "python3 ~/.config/pushup-challenge/tracker.py --hook" }
        ]
      }
    ]
  }
}
```

For a single project instead of globally, put the same block in that project's
`.claude/settings.json`.

The `--hook` mode is silent unless it decides to nudge, so it's safe to leave on — it
won't interrupt you outside your window, on weekends, or once you've hit the day's max.
