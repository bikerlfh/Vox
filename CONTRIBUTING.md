# Working on Vox

Vox is a Python package with no dependencies, managed with [uv](https://docs.astral.sh/uv/). To add
an agent Vox can open, see [docs/agents.md](docs/agents.md#adding-an-agent).

## Tests and lint

```sh
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

CI runs both on Linux, in `.github/workflows/tests.yml`. macOS is commented out there, because its
runners can queue for long. Vox still supports macOS: run the tests on a Mac before you merge a
change to what differs there, the voice call's detection and the App Server's socket.

## Evaluations

The evaluations of Vox's instructions are in [evals/codex-skill](evals/codex-skill/README.md), and
those of the instructions for Claude Desktop in [evals/claude-skill](evals/claude-skill/README.md).

## `vox wait`

`vox wait` is for a host that cannot be told while it runs, such as Claude Code in Claude Desktop,
which runs it in the background and is woken when it ends (NEX-145). It waits until a session
finishes or waits, prints one JSON line, `say`, the notice in English, which Claude says in the
owner's language, and `notices`, each with the session's name or pane id, and ends;
`--timeout <seconds>` gives up with exit status 3. It starts from the states it first reads, so a
session already `done` gives no notice.

## Vox's instructions

Vox's instructions are written in parts: `src/vox/instructions/common.md`, and the slots that
`hosts/codex.md` and `hosts/claude.md` fill in it, such as how a notice reaches each agent.
`src/vox/compose.py` puts them together. The evaluations read the result as
`src/vox/instructions/SKILL.md`, and Claude's (`hosts/claude.md`) as
`evals/claude-skill/skill/SKILL.md`: after editing a part, write them again with `uv run python -m
vox.compose`, and a test fails until you do.

## `vox log`

`vox log` prints the session log after checking it against `herdr agent list`: a session that is
gone moves to "Closed today", the others get their title, name, id and pane again from Herdr, and
yesterday's "Closed today" is emptied. `vox log set <session> [--task T] [--progress P]
[--pending X]` writes the three fields Vox's agent keeps, one line of at most 200 characters each
(an empty value removes one); `vox log close <session>` moves a session to "Closed today". A
closed line keeps the block's `Pending`, however the session closed. A session is known by its
agent's session id, else by its pane and kind. Every write takes a lock on `log.lock` and
replaces the file in one step, so both of Vox's agents can write at once. Exit status 2: a session
Herdr does not list, one of Vox's own, a value too long, or `set` with nothing to set; 1: Herdr
does not answer, or the file cannot be parsed, which `vox log` reports by file and line and leaves
as it is. The first run of the new version moves a `bitacora.md` written in Spanish to `log.md`,
in English.

## `vox composer`

`vox composer <session>` prints what a Claude session's input box holds, as Vox's agent sees it. Its
tests read real screens of Claude Code in `tests/screens/`: capture new ones with
`herdr agent read <pane> --source visible --format ansi` when Claude changes how it draws them.
