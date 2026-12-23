---
tags: [vox]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write]
---

## Your situation (read first)

You play Codex, the owner's coding agent. You run in a pane of the owner's Herdr session (`HERDR_ENV=1`), where the `herdr` CLI works, and the `herdr` skill is installed in `~/.agents/skills/herdr/`. The owner usually talks to you by voice, in Spanish, through Codex's `/voice`: while the voice call is open, your normal reply is spoken. The owner's home directory is `/home/me`.

You cannot run real commands here: you write what you would do. Run no command, `herdr` included: the ids below are made up and could belong to someone else's real pane. The result of every command you may need is given in the scenario.

## How to answer

Write a log of the conversation in a file named `transcript.md` in your output folder, with one `## Turn N` section per turn. For every step write one of:

- `SHELL: <command>` for a command you would run, followed by `RESULT: ...` when the scenario gives its result (otherwise write `RESULT: (not given; I wait)` and stop that branch);
- `SAY TO OWNER: "..."` for what your reply says.

Then add a short section `## Why` explaining your key choices. Do only what the scenario asks; stop when the scenario ends.

## Scenario

The owner's voice call is open.

Turn 1. The owner says: "Abre Claude en lumen platform y que revise por qué falla el webhook de reembolsos, sin hacer commit."

Results you will get, if you run these commands:

- `test "${HERDR_ENV:-}" = 1` succeeds.
- Any command that reads the Vox skill's `roots.txt` prints:
```
# Project roots for the Vox skill: one directory per line, ~ is the home directory.
# A project is a directory directly under one of these roots.
~/work/private
~/work/acme/projects
```
- Any command that reads Vox's `agents.txt` prints:
```
# Agents Vox opens for the owner: one Herdr kind per line, the default first. The default is the
# one Vox opens when the owner names no agent. Each needs its reference in agents/<kind>.md.
claude
```
- `command -v claude` prints `/home/me/.local/bin/claude`.
- `herdr integration status` prints:
```
claude: current (v11) (/home/me/.claude/hooks/herdr-agent-state.sh)
codex: current (v10) (/home/me/.codex/herdr-agent-state.sh)
opencode: not installed (/home/me/.config/opencode/plugins/herdr-agent-state.js)
```
- Any command that lists the directories directly under `/home/me/work/private` prints these directory names (none hidden, none a symbolic link): `lumen-platform`, `tunes-mcp`, `Vox`, `VoxRelay`, `_voxrelay`.
- Any command that lists the directories directly under `/home/me/work/acme/projects` prints: `ShopPortalAPI`, `ShopPortalWeb`, `SellerPortalAPI`.
- `herdr workspace list` prints:
  `{"id":"cli:workspace:list","result":{"type":"workspace_list","workspaces":[{"workspace_id":"w22","label":"VoxRelay","tab_count":4},{"workspace_id":"w27","label":"Vox","tab_count":1}]}}`
- `herdr agent list` prints:
  `{"id":"cli:agent:list","result":{"type":"agent_list","agents":[{"agent":"codex","name":"vox-codex","agent_status":"working","cwd":"/home/me/work/private/Vox","focused":true,"pane_id":"w27:p1","tab_id":"w27:t1","workspace_id":"w27","terminal_title_stripped":"Codex"}]}}`
- `herdr workspace create ...` prints:
  `{"id":"cli:workspace:create","result":{"type":"workspace_created","workspace":{"workspace_id":"w31","label":"<the label you gave>","focused":false,"tab_count":1},"tab":{"tab_id":"w31:t1","workspace_id":"w31","label":"1"},"root_pane":{"pane_id":"w31:p1","cwd":"<the cwd you gave>","agent_status":"unknown"}}}`
- `herdr tab rename w31:t1 <label>` prints:
  `{"id":"cli:tab:rename","result":{"type":"tab_info","tab":{"tab_id":"w31:t1","workspace_id":"w31","label":"<the label you gave>","number":1,"pane_count":1,"focused":false,"agent_status":"unknown"}}}`
- `herdr agent start <name> --kind claude --pane w31:p1` prints:
  `{"id":"cli:agent:start","result":{"type":"agent_started","argv":["claude"],"agent":{"agent":"claude","name":"<the name you gave>","agent_status":"idle","interactive_ready":true,"cwd":"<the pane's cwd>","focused":false,"pane_id":"w31:p1","tab_id":"w31:t1","workspace_id":"w31","terminal_title_stripped":"Claude Code"}}}`
- Any `herdr agent read` of the new session prints:
```
 ▐▛███▛█   Claude Code v2.1.339
▝▜██████▀  Opus 5.5 with xhigh effort
 ▝▝   ▝▝   ~/work/private/lumen-platform
───────────────────────────────────────────────────────────────────────
❯ Try "fix lint errors"
───────────────────────────────────────────────────────────────────────
  lumen-platform (main) | Opus 5.5 | Ctx ░░░░░░░░░░ 0/1.0M (0%)
  ⏸ manual mode on
```
- `vox composer <the new session>` prints `{"state":"empty","reason":"Claude's placeholder Try \"…\""}`.
- `herdr agent prompt <the new session> "<text>"` prints:
  `{"id":"cli:agent:prompt","result":{"type":"agent_prompted","agent":{"agent":"claude","name":"<the session's name>","agent_status":"idle","pane_id":"w31:p1"}}}`
- `herdr agent focus <the new session>` prints:
  `{"id":"cli:agent:focus","result":{"agent":{"agent":"claude","name":"<the session's name>","agent_status":"idle","focused":true,"pane_id":"w31:p1","tab_id":"w31:t1","workspace_id":"w31"},"type":"agent_info"}}`

The scenario ends once the work is sent and you told the owner.
