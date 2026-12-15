#!/usr/bin/env bash
# Install no-slop-studio as a skill for Claude Code and/or Hermes (symlink, so git pull updates it).
# Safe by design: no sudo, no network, no downloads. It only makes symlinks named `no-slop-studio` inside agent
# folders that already exist (~/.claude, ~/.hermes/skills), and it never replaces a real file or folder: if
# <dir>/no-slop-studio exists and is not a symlink it skips it and says so.
set -euo pipefail
if [ "$(id -u)" = 0 ]; then
  echo "Refusing to run as root: install into your own user's agent folders as yourself." >&2
  exit 1
fi
SRC="$(cd "$(dirname "$0")" && pwd -P)"
done_any=0
link() {
  local dir="$1" dest="$1/no-slop-studio" old
  [ -d "$(dirname "$dir")" ] || { echo "skip $dir: $(dirname "$dir") does not exist"; return 0; }
  [ -d "$dir" ] || mkdir "$dir"   # one level only, inside an agent folder that already exists
  if [ -e "$dest" ] && [ ! -L "$dest" ]; then
    echo "skip $dest: a real file or folder is there; move it away first (nothing was changed)" >&2
    return 0
  fi
  if [ -L "$dest" ]; then
    old="$(readlink "$dest")"
    [ "$old" = "$SRC" ] || echo "replacing symlink $dest (was -> $old)"
  fi
  ln -sfn "$SRC" "$dest"
  echo "linked -> $dest"
  done_any=1
}
if [ -d "$HOME/.claude" ]; then link "$HOME/.claude/skills"; fi
if [ -d "$HOME/.hermes/skills" ]; then link "$HOME/.hermes/skills/creative"; fi
if [ -d "$HOME/.hermes/team-skills" ]; then link "$HOME/.hermes/team-skills"; fi
[ "$done_any" = 1 ] || echo "No ~/.claude or ~/.hermes skills folder found. Point your agent at $SRC/SKILL.md."
[ -f "$SRC/house/HOUSE.md" ] || echo "Next: cp house/HOUSE.example.md house/HOUSE.md and fill it in."
echo "Restart running agent sessions so they pick up the skill."
