#!/usr/bin/env bash
# Install no-slop-studio as a skill for Claude Code and/or Hermes (symlink, so git pull updates it).
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
done_any=0
link() { mkdir -p "$1"; ln -sfn "$SRC" "$1/no-slop-studio"; echo "linked -> $1/no-slop-studio"; done_any=1; }
[ -d "$HOME/.claude" ] && link "$HOME/.claude/skills"
if [ -d "$HOME/.hermes" ]; then
  link "$HOME/.hermes/skills/creative"
  [ -d "$HOME/.hermes/team-skills" ] && link "$HOME/.hermes/team-skills"
fi
[ "$done_any" = 1 ] || echo "No ~/.claude or ~/.hermes found. Point your agent at $SRC/SKILL.md."
[ -f "$SRC/house/HOUSE.md" ] || echo "Next: cp house/HOUSE.example.md house/HOUSE.md and fill it in."
echo "Restart running agent sessions so they pick up the skill."
