#!/usr/bin/env bash
# Install the Push-Up Challenge tracker globally:
#   • tracker.py            -> ~/.config/pushup-challenge/
#   • Claude Code skills    -> ~/.claude/skills/{pushup-log,pushup-setup}
#   • Codex prompts         -> ~/.codex/prompts/{pushup-log,pushup-setup}.md
# Re-run after a `git pull` to update. Your data (config/log) is never touched.
#
# Options:
#   --exercise NAME   what you're counting (push-ups, sit-ups, dumbbell curls, …)
#                     /pushup-log then logs that. Default: push-ups.
set -euo pipefail

EXERCISE=""
while [ $# -gt 0 ]; do
  case "$1" in
    --exercise) EXERCISE="${2:-}"; shift 2 ;;
    --exercise=*) EXERCISE="${1#*=}"; shift ;;
    -h|--help) grep '^#' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOME_DIR="$HOME/.config/pushup-challenge"
CLAUDE_SKILLS="$HOME/.claude/skills"
CODEX_PROMPTS="$HOME/.codex/prompts"

echo "Installing the Push-Up Challenge tracker…"

mkdir -p "$HOME_DIR"
cp "$SRC/tracker.py" "$HOME_DIR/tracker.py"
chmod +x "$HOME_DIR/tracker.py"
echo "  • tracker.py        → $HOME_DIR/"

if [ -n "$EXERCISE" ]; then
  printf '{\n  "exercise": "%s"\n}\n' "$EXERCISE" > "$HOME_DIR/defaults.json"
  echo "  • default exercise  → $EXERCISE (used by --init)"
fi

mkdir -p "$CLAUDE_SKILLS"
for s in pushup-log pushup-setup; do
  rm -rf "${CLAUDE_SKILLS:?}/$s"
  cp -R "$SRC/skills/$s" "$CLAUDE_SKILLS/$s"
  echo "  • Claude skill      → $CLAUDE_SKILLS/$s/"
done

mkdir -p "$CODEX_PROMPTS"
cp "$SRC/codex/prompts/"*.md "$CODEX_PROMPTS/"
echo "  • Codex prompts     → $CODEX_PROMPTS/"

cat <<'EOF'

Done! Next steps:

  1. Set up your challenge (asks half vs full):
       /pushup-setup            (in Claude Code or Codex)
     …or directly:
       python3 ~/.config/pushup-challenge/tracker.py --init --challenge half   # or: full

  2. Log a set any time:
       /pushup-log 20           …or "I did 20 push-ups"
       python3 ~/.config/pushup-challenge/tracker.py --log 20

  3. Check your standing:
       /pushup-log              (no number)

  4. (Optional) Turn on automatic nagging in Claude Code — see hooks/README.md.

This tool only logs and nags locally. You still bank your reps on the official site.
EOF
