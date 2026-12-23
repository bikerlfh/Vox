#!/bin/sh
# Install Vox, or upgrade it: run it again (NEX-130).
#
#   ./install.sh
#
# Installs this checkout with `uv tool install` (the `vox` command lands in
# `uv tool dir --bin`, usually ~/.local/bin). Vox's instructions ship inside the
# package: `vox start` gives them to its own Codex only, as the App Server's
# developer_instructions (NEX-133). So does an example roots.txt; your own
# project roots stay in ~/.config/vox/roots.txt, which this script does not
# touch. No skill is copied: any
# Codex session reads $CODEX_HOME/skills, and other agents, Claude Code among
# them, read ~/.agents/skills. A running Vox keeps the old code until
# `vox stop` and `vox start`.
#
# It writes nothing else: not your shell startup files, ~/.claude, Codex's or
# Herdr's configuration. It removes the copies of the Vox skill that an
# earlier ./install.sh put in $CODEX_HOME/skills/vox or ~/.agents/skills/vox.
set -eu

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)

if ! command -v uv >/dev/null 2>&1; then
  echo "install.sh: uv is required (https://docs.astral.sh/uv/)" >&2
  exit 1
fi

# --reinstall: a new build of this checkout even when the version did not change.
# uv itself warns when its bin directory is not on PATH.
uv tool install --reinstall "$here"

# Only the Vox skill: another skill named vox stays.
for old_skill in "${CODEX_HOME:-$HOME/.codex}/skills/vox" "$HOME/.agents/skills/vox"; do
  if [ -f "$old_skill/SKILL.md" ] && grep -qx 'name: vox' "$old_skill/SKILL.md"; then
    rm -rf "$old_skill"
    echo "install.sh: removed the old skill copy $old_skill"
  fi
done
