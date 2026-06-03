Log push-ups for The Push-Up Challenge using the local tracker. This only logs to a
local scoreboard — it does NOT submit anything to the official website.

The user's input: $ARGUMENTS

Parse a rep count from that input:
- a plain number N → N reps
- "N each set/side/round" or "N x M" → multiply them
- "skip" / "rest" / "0" → 0 reps
- no number at all → it's a status check; do NOT log

If there are reps to log, run:
```
python3 ~/.config/pushup-challenge/tracker.py --log <reps> --note "manual /pushup-log"
```
If it's just a status check, run:
```
python3 ~/.config/pushup-challenge/tracker.py --status
```

Then relay the standing the script prints. Keep the tone light and no-guilt: the daily
number is only the minimum, overachieving toward the comfy-max is the real goal, and
skipping is always fine. If the script says there's no config, run `/pushup-setup` first.
