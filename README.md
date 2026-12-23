# Vox

Drive your coding agents by voice: Claude Code, Codex and OpenCode.

You talk to one agent, Vox's agent. It opens sessions of your coding agents, delegates work to them,
reads what they wrote, tells you what is done or waiting, and answers their questions and
permission requests with what you decide. When a session finishes or waits, you hear a notice
without asking.

The sessions live in [Herdr](https://herdr.dev), a terminal multiplexer for coding agents: you can
watch them and type in them yourself at any time. Vox drives them with the `herdr` CLI.

<!-- Demo: a screenshot or a short recording goes here. -->

You say things like:

- "Open Claude in portal and ask it to fix the login."
- "What's new?"
- "How's the payments one going?"
- "Tell it yes."

Talk in your own language: Vox answers in it. It has been tried live in Spanish only.

## Two ways to talk to it

Vox's agent is either Codex or Claude. Use one at a time: with both, every notice comes twice.

| | With Codex | With Claude Desktop |
| --- | --- | --- |
| You talk to | a Codex that `vox start` opens in Herdr, with `/voice` | a Claude Code conversation in Claude Desktop, with its voice |
| It gets Vox's instructions | from `vox start` | when you type `/vox` |
| Notices | `vox watch` speaks them into the call, once nobody talks | `vox wait` wakes Claude, who says them |
| A session on your screen | Codex moves the focus to its own pane for the send, then back | Claude never moves the focus: it sends only when the input box holds no text of yours |
| It asks before a command | never: Codex runs without a sandbox | unless your permissions allow it |
| A Claude Code session asks for a permission | Codex answers it once you decide | you approve it yourself in its tab; Claude only sends your "no" |

Read [Safety](#safety) before you choose.

## Requirements

- Linux or macOS. Vox was tried live on macOS 26 with both Codex and Claude Desktop.
- [uv](https://docs.astral.sh/uv/).
- [Herdr](https://herdr.dev) 0.9.2 or later; Vox was tried with 0.9.5. With an older one, a session
  that finishes while you have it on screen gives no notice.
- The coding agents you want to drive, each with
  [Herdr's integration for it](docs/agents.md).
- To talk to Vox, one of:
  - [Codex](https://github.com/openai/codex). Vox was tried with 0.175.0 on Linux and 0.179.0 on
    macOS; `vox start` warns about other versions.
  - Claude Desktop, with its Code tab and its voice.

## Quick start

1. Install Vox. Run `./install.sh` again to upgrade.

   ```sh
   git clone https://github.com/bikerlfh/Vox.git
   cd Vox
   ./install.sh
   ```

2. Save Herdr's skill, which Vox's instructions load, and install Herdr's integration
   for each agent you use: `claude`, `codex` or `opencode`.

   ```sh
   mkdir -p ~/.agents/skills/herdr
   herdr --skill > ~/.agents/skills/herdr/SKILL.md
   herdr integration install claude
   ```

3. Tell Vox where your projects are: one folder per line, each holding projects. Without this file,
   Vox looks in `~/projects`.

   ```sh
   mkdir -p ~/.config/vox
   cp src/vox/instructions/roots.txt ~/.config/vox/roots.txt    # then edit it
   ```

4. Start talking.

   **With Codex:** run `vox start`, go to the Herdr workspace `vox` and open the call with `/voice`.
   `vox stop` closes it all.

   **With Claude Desktop:** add `Bash(herdr:*)` and `Bash(vox:*)` to the `allow` list of your Claude
   Code permissions, open a Code session in this repository's folder, type `/vox` and turn the
   voice on. Without those permissions, Claude asks before each command.

## Safety

**With Codex, Vox's agent runs any command on your machine, without a sandbox and without
asking.** `vox start` starts it that way on purpose: a Codex waiting on an approval is blocked,
and every notice sent to it meanwhile is lost. Nothing stops a wrong command except Codex's own
judgement and the rules of Vox's instructions.

**With Claude Desktop, your own permissions decide.** The `allow` entries above let Claude run any
`herdr` and `vox` command without asking; everything else follows your Claude Code settings.

## What Vox never does

These are rules in the instructions of Vox's agent and limits of the `vox` command. In short, Vox
never:

- opens or closes the microphone;
- answers an agent's question or permission request before you decide;
- edits or clears text you left in an agent's input box;
- puts what an agent wrote in a notice: it says only which session finished or waits;
- closes or renames a session it did not open, unless you ask;
- writes the configuration of Codex, Claude Code, OpenCode or Herdr;
- keeps anything on disk but a short [log of its sessions](docs/usage.md#session-log).

The [full list](docs/behavior.md) has the details and the exceptions.

## Uninstall

```sh
vox stop
./uninstall.sh
```

It removes the `vox` command. [What stays](docs/usage.md#uninstall) is yours to remove.

## More

- [Using Vox](docs/usage.md): titles, focus, notices, the session log and each way to talk to it.
- [Agents Vox can open](docs/agents.md): what each one needs, and how to add another.
- [What Vox never does](docs/behavior.md): the full list.
- [Working on Vox](CONTRIBUTING.md): tests, evaluations and internals.

## License

[MIT](LICENSE).
