"""Vox's instructions for one host, put together from a common part and the host's own (NEX-144).

`instructions/common.md` holds what every host shares: opening sessions, delegating, "¿Qué hay?",
answering dialogs. Each `{{name}}` in it is a slot that `instructions/hosts/<host>.md` fills: the
host's own text, such as how a notice reaches it and where it moves the focus before a send. A
host file is a list of slots, each starting with a line `<!-- slot: name -->`; what comes before
the first one is a comment for whoever edits it.

The Codex of `vox start` gets `instructions("codex")` as its `developer_instructions`. Claude Code
in Claude Desktop gets `instructions("claude")` through `vox instructions claude`, which the `/vox`
skill runs (NEX-146). The evaluations' runner reads `instructions/SKILL.md` as a skill, so that
file is `skill("codex")`; Claude's is `evals/claude-skill/skill/SKILL.md`. Tests keep both in step,
and `python -m vox.compose` writes them again.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

INSTRUCTIONS = Path(__file__).parent / "instructions"
SLOT_LINE = re.compile(r"^<!-- slot: ([a-z0-9-]+) -->$", re.MULTILINE)
SLOT = re.compile(r"\{\{([a-z0-9-]+)\}\}")
# Filled in the skill's front matter, not in the body.
FRONT_MATTER_SLOTS = {"description"}


class Unfilled(Exception):
    """A slot of the common part has no text in the host file, or the host has one too many."""


def slots(host: str) -> dict[str, str]:
    text = (INSTRUCTIONS / "hosts" / f"{host}.md").read_text()
    parts = SLOT_LINE.split(text)[1:]
    found = {}
    for name, value in zip(parts[::2], parts[1::2], strict=True):
        if name in found:
            raise Unfilled(f"hosts/{host}.md fills the slot {name} twice")
        found[name] = value.strip("\n")
    return found


def body(host: str) -> str:
    """The instructions without front matter, as the host's agent gets them."""
    common = (INSTRUCTIONS / "common.md").read_text()
    filled = slots(host)
    wanted = set(SLOT.findall(common)) | FRONT_MATTER_SLOTS
    if missing := wanted - filled.keys():
        raise Unfilled(f"hosts/{host}.md does not fill {', '.join(sorted(missing))}")
    if extra := filled.keys() - wanted:
        raise Unfilled(f"hosts/{host}.md fills {', '.join(sorted(extra))}, unused")
    return SLOT.sub(lambda match: filled[match[1]], common)


def instructions(host: str) -> str:
    """What the host's agent gets: the body, then the file of the project roots and the folder of
    Vox's files, which it names."""
    return f"{body(host).strip()}\n\nVox's roots: {roots_file()}\nVox's folder: {INSTRUCTIONS}\n"


def roots_file() -> Path:
    """The owner's project roots: `$XDG_CONFIG_HOME/vox/roots.txt` (`~/.config/vox/roots.txt`) when
    it exists, else the example `roots.txt` that ships with Vox.

    The owner's own file lives outside the repository and the package, so that `./install.sh`
    keeps it and the repository names no one's folders.
    """
    config = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    own = Path(config) / "vox" / "roots.txt"
    return own if own.is_file() else INSTRUCTIONS / "roots.txt"


def skill(host: str) -> str:
    """The instructions as a skill, with the front matter the evaluations' runner reads."""
    description = slots(host)["description"]
    return f"---\nname: vox\ndescription: {description}\n---\n\n{body(host)}"


# Where the evaluations' runner reads each host's skill: next to `agents/`, `agents.txt` and
# `roots.txt`, which Claude's reaches through symbolic links.
SKILL_FILES = {
    "codex": INSTRUCTIONS / "SKILL.md",
    "claude": Path(__file__).parents[2] / "evals" / "claude-skill" / "skill" / "SKILL.md",
}


if __name__ == "__main__":
    for host, path in SKILL_FILES.items():
        path.write_text(skill(host))
