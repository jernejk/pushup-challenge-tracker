Set up the user's Push-Up Challenge tracker. This is a short, friendly interview. The
tracker only logs and nags locally — it never submits to the official website.

1. Ask which challenge they registered for:
   - Half challenge — lighter commitment, default total ≈ 1,654 reps.
   - Full challenge — full commitment, default total ≈ 3,249 reps.
   Explain plainly that this only sets the *minimum daily pace* the tracker nudges toward —
   it's a floor, not a stick. Overachieving is welcome; skipping is guilt-free. The totals
   are rough defaults; they can give their exact number from the site instead.

2. Optionally confirm dates. Default start = today, end = start + 23 days (standard ~24-day run).

3. Write the config (add --total / --start / --end / --force as needed):
```
python3 ~/.config/pushup-challenge/tracker.py --init --challenge <half|full>
```

4. Relay the plan it prints (daily minimum, comfy-max, no-guilt reminder). Then tell them to
   log sets with `/pushup-log 20` (or by describing a set), and check standing with
   `/pushup-log` (no number).

Keep it short and upbeat — the goal is to make showing up easy, not to add pressure.
