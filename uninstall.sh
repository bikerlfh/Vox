#!/bin/sh
# Uninstall Vox: remove what ./install.sh wrote, and nothing else (NEX-130).
#
#   vox stop
#   ./uninstall.sh
#
# Removes the uv tool `vox`, with the instructions inside it, and the copies of
# the Vox skill that an earlier ./install.sh put in $CODEX_HOME/skills/vox
# (~/.codex/skills/vox by default) or ~/.agents/skills/vox. Stop Vox first:
# once the command is gone, `herdr workspace close` is left to close a Vox
# that still runs. This checkout and its .venv stay.
set -eu

if command -v uv >/dev/null 2>&1 && uv tool list 2>/dev/null | grep -q '^vox '; then
  uv tool uninstall vox
else
  echo "uninstall.sh: vox is not installed as a uv tool; nothing to remove there"
fi

# Only the Vox skill: another skill named vox stays.
for old_skill in "${CODEX_HOME:-$HOME/.codex}/skills/vox" "$HOME/.agents/skills/vox"; do
  if [ -f "$old_skill/SKILL.md" ] && grep -qx 'name: vox' "$old_skill/SKILL.md"; then
    rm -rf "$old_skill"
    echo "uninstall.sh: removed the old skill copy $old_skill"
  fi
done
