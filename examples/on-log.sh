#!/usr/bin/env bash
# Example completion hook for the Push-Up Challenge tracker.
#
# Wire it up by setting "command" in ~/.config/pushup-challenge/config.json:
#   "actions": { "command": "~/path/to/on-log.sh" }
#
# After every `--log`, the tracker runs your command and gives it the event two ways:
#   1. The full event as JSON on STDIN.
#   2. Each field as a PUSHUP_* environment variable (uppercased), e.g.
#      PUSHUP_REPS, PUSHUP_TODAY_DONE, PUSHUP_CUM_DONE, PUSHUP_REMAINING,
#      PUSHUP_HIT_TODAY_MIN, PUSHUP_HIT_TODAY_MAX, PUSHUP_CHALLENGE_COMPLETE, …
#
# The edge-crossing flags (PUSHUP_HIT_TODAY_MIN / _MAX / _CHALLENGE_COMPLETE) are
# "True" only on the log that *just* crossed that line — handy for one-shot actions.
#
# This is the seam to plug in your own automation: publish stats somewhere, post to
# chat, set a light, trigger a deploy — whatever. Errors here never break logging.
set -euo pipefail

event_json="$(cat)"   # full event on stdin (parse with jq if you like)

echo "logged ${PUSHUP_REPS} ${PUSHUP_EXERCISE}: ${PUSHUP_TODAY_DONE} today, ${PUSHUP_CUM_DONE}/${PUSHUP_GRAND_TOTAL} overall"

if [ "${PUSHUP_HIT_TODAY_MIN:-False}" = "True" ]; then
  echo "🎯 just cleared today's minimum — nice."
  # e.g. terminal-notifier -message "Daily push-ups done!"  (macOS)
fi

if [ "${PUSHUP_CHALLENGE_COMPLETE:-False}" = "True" ]; then
  echo "🏆 challenge complete — go wild here (publish, celebrate, deploy, …)."
  # This is where JK hangs the /now-publishing routine, for example.
fi

# The raw event is available too:
# echo "$event_json" | jq .
: "${event_json:-}"
