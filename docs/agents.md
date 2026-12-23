# Agents Vox can open

Vox opens the agents listed in
[`src/vox/instructions/agents.txt`](../src/vox/instructions/agents.txt), one Herdr kind per line.
The first is the one it opens when you name no agent ("open a session in portal"). Each one needs:

- its program on your `PATH`;
- Herdr's integration for it, `current` in `herdr integration status`. Without it, Herdr can get the
  agent's states wrong and you may get no notice when it finishes or waits.

| Agent | Kind | Herdr integration |
| --- | --- | --- |
| Claude Code | `claude` | `herdr integration install claude` |
| Codex | `codex` | `herdr integration install codex` |
| OpenCode | `opencode` | `herdr integration install opencode` |

Before opening one, Vox's agent checks both, and tells you what is missing instead of opening it.
Vox installs nothing itself. To change the agents or the default, edit `agents.txt` and run
`./install.sh` again.

Each agent Vox opens has a reference in
[`src/vox/instructions/agents/`](../src/vox/instructions/agents): the names you use for it, how its
input box and its dialogs look and which keys answer them. Vox's agent reads it before it opens a
session of that agent or types into one. A session of an agent with no reference, opened by hand, is
still listed and read, but Vox's agent types nothing into it and answers none of its dialogs.

Whether an agent asks before a command depends on its own settings. A Codex session with approval
settings that never ask, for example, waits on no dialog.

## Adding an agent

To add an agent Herdr supports (`herdr agent start --help` lists them):

1. Install it and Herdr's integration for it.
2. Write `agents/<kind>.md` from its real panes, read with `herdr agent read`: its names, its
   empty and non-empty input box, a real permission dialog with the key for each choice, what it
   does with text sent while it works and what it shows at startup. Try each key in a test
   session.
3. Add its kind to `agents.txt`, and an evaluation case for its dialog in `evals/codex-skill`
   and `evals/claude-skill`.
