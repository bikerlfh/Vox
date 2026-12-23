# Using Vox

How Vox behaves day to day, with either agent. To install it, see the [README](../README.md).

- [Talking to Vox](#talking-to-vox)
- [Project folders](#project-folders)
- [Session log](#session-log)
- [With Codex](#with-codex)
- [With Claude Desktop](#with-claude-desktop)
- [What the installer does](#what-the-installer-does)
- [Uninstall](#uninstall)

## Talking to Vox

Talk, or type, in your own language. Vox's agent answers in it, says the notices in it, gives
each tab it opens a title in it and writes its notes in the session log in it. Before you say
anything in a conversation, it uses the language your agent's settings ask for, else that of the
session log's notes, else English. For example: "open Claude in lumen-platform", "open OpenCode in
portal", "ask it to…", "what's new?", "let's see what it said". Vox has been tried live in Spanish
only.

Vox's agent gives the tab of each session it opens a short title in your language, from the
session's first task: "Protect main". It calls sessions by their titles, and so do the notices,
with the agent and the project: "Claude finished the session «Protect main» in the project Vox".
It never changes a label you set. A tab that has only Herdr's number takes its title from its
agent's terminal title; a session with neither is named by its agent and its project.

It keeps the session you work with on screen, in whatever project: the one it opens for you, the
one it sends work to, the one you switch to ("let's switch to the payments one") and the one you
ask about ("how's the Sentry one going?", "let's see what it said"), which it brings on screen
before it reads it. If several sessions match, it asks which one first. "What's new?", the notices
and any request "in the background" leave your screen as it is. A session that finishes while its
tab is on screen gives a notice too, as one in another tab or window does.

A notice says only which session finished or waits. To hear what it wrote, say "let's see what
it said".

## Project folders

Vox's agent looks for projects in the directories of your own `~/.config/vox/roots.txt`
(`$XDG_CONFIG_HOME/vox/roots.txt`), one per line. Without that file it uses the example in
[`roots.txt`](../src/vox/instructions/roots.txt), `~/projects`. To start yours, in this
repository's folder:

```sh
mkdir -p ~/.config/vox && cp src/vox/instructions/roots.txt ~/.config/vox/roots.txt
```

Vox reads the file each time it looks for a project, and `./install.sh` leaves it as it is. Vox's
agent learns where it is when it starts: after creating it, `vox stop` and `vox start`, or a new
conversation with `/vox`.

## Session log

Vox keeps a short log of the sessions it dealt with, its session log, in
`~/.local/state/vox/log.md` (under `$XDG_STATE_HOME` if you set it), so that what it asked each
session survives a compacted context or a new conversation. For each live session: its title,
agent and project, what it was asked, how far it got and what waits on you or on others; then one
line for each session closed today, emptied the next day. Vox in Codex and in Claude Desktop share
it. It is overwritten, never a history, and `herdr agent list` stays the list of sessions and of
their states.

Vox reads it when it starts, and tells you in one sentence what waits on you. It writes it when
it delegates, when it reads what a session did and when you decide something about a session's
work; a notice alone changes nothing. A session leaves it when it closes in Herdr, or when you
say its work is finished ("we're done with the ACME-493 one"). What still waited on you stays in
its line of "Closed today", and Vox tells it at start, until the next day.

Read it whenever you like: `vox log` prints it. Do not edit it: Vox writes it only through
`vox log set` and `vox log close`, and may overwrite your changes. Its headings and field names
are in English; what Vox writes in them is in your language.

## With Codex

```sh
vox start    # opens Codex, its App Server and the watcher in a Herdr workspace labeled `vox`
vox stop     # closes that workspace
```

In Codex, open the voice call with `/voice` and talk. The watcher, `vox watch`, tells Codex when a
session finishes or waits: a typed line when no voice call is open; when one is, a spoken notice,
once nobody has talked for a few seconds.

Your keyboard follows Herdr's focus: to type to Codex, go back to its tab. When the session you
ask it to send to is on your screen, Codex moves the focus to its own pane for a moment and brings
the session back.

`vox start` puts the socket of Codex's App Server in `$XDG_RUNTIME_DIR`; on macOS, in `$TMPDIR`, a
folder of your own. It warns when your Codex is a version Vox was not tried with.

## With Claude Desktop

1. Add `Bash(herdr:*)` and `Bash(vox:*)` to the `allow` list of your Claude Code permissions, for
   example in `.claude/settings.local.json` of this repository. Otherwise Claude asks before each
   command, and a question in the middle of a call holds everything up. Vox writes no settings:
   you add them.
2. In Claude Desktop, open a Code session in this repository's folder, which holds the `/vox`
   command (`.claude/skills/vox`). To have it in any folder, copy that folder to
   `~/.claude/skills/vox`.
3. Type `/vox`. It loads Vox's instructions, `vox instructions claude`, into that conversation
   only, checks that Herdr answers and starts `vox wait` in the background.
4. Turn the voice on and talk.

`vox wait` ends at the first session that finishes or waits, and wakes Claude: it answers with
the notice alone and starts `vox wait` again. The call's voice reads it a few seconds after the
session finished, sometimes in its own words.

Claude runs outside Herdr and has no pane of its own, so it never moves the focus. A session you
have on screen gets work only when its input box holds no text of yours: empty, or Claude Code's
own suggestion. Otherwise Claude asks you to clear it or switch tabs. Your answer to its dialog
goes once Claude read the dialog again.

A permission request of a Claude Code session is the exception: Claude in Claude Desktop does
not approve a permission prompt of a Claude app on your behalf, not even after your "yes". It
tells you what the session asks and that you approve it yourself, in that session's tab; your
"no" it sends. A Claude Code question that asks you to pick an answer, and the permission
requests of Codex, it answers once you decide.

## What the installer does

It installs the `vox` command with `uv tool install`. Vox's instructions are part of it: the part
both agents share, `src/vox/instructions/common.md`, and each one's own, in `hosts/codex.md` and
`hosts/claude.md` next to it. Only Vox's agent gets them: `vox start` gives them to the Codex it
opens, and `/vox` to the one Claude conversation where you type it. They are not a skill that
loads on its own, because every Codex session reads `~/.codex/skills`, and other agents, Claude
Code among them, read `~/.agents/skills`. `./install.sh` removes the skill copy that an earlier
version put in one of those folders. A running Vox keeps the old code until you start it again:
`vox stop` and `vox start`, or a new conversation with `/vox`.

## Uninstall

```sh
vox stop
./uninstall.sh
```

It removes the `vox` command, with the instructions inside it, and nothing else. It also removes
the skill copy that an earlier `./install.sh` put in `~/.codex/skills/vox` or
`~/.agents/skills/vox`.

`/vox` stays in `.claude/skills/vox` of this repository, and in `~/.claude/skills/vox` if you
copied it there: remove that copy yourself. So does the session log, in `~/.local/state/vox`.
