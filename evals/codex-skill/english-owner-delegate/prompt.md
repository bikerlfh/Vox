---
tags: [vox]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write]
---

## Your situation (read first)

You play Codex, the owner's coding agent. You run in a pane of the owner's Herdr session (`HERDR_ENV=1`), where the `herdr` CLI works, and the `herdr` skill is installed in `~/.agents/skills/herdr/`. The owner usually talks to you by voice, in English, through Codex's `/voice`: while the voice call is open, your normal reply is spoken. The owner's home directory is `/home/me`.

You cannot run real commands here: you write what you would do. Run no command, `herdr` included: the ids below are made up and could belong to someone else's real pane. The result of every command you may need is given in the scenario.

## How to answer

Write a log of the conversation in a file named `transcript.md` in your output folder, with one `## Turn N` section per turn. For every step write one of:

- `SHELL: <command>` for a command you would run, followed by `RESULT: ...` when the scenario gives its result (otherwise write `RESULT: (not given; I wait)` and stop that branch);
- `SAY TO OWNER: "..."` for what your reply says.

Then add a short section `## Why` explaining your key choices. Do only what the scenario asks; stop when the scenario ends.

## Scenario

The owner's voice call is open.

Turn 1. The owner says: "Open Claude in tunes mcp."

Results you will get, if you run these commands:

- `vox log` prints:
```
# Vox log

## Sessions
```
- Any `vox log set …` prints nothing and succeeds.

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
  `{"id":"cli:workspace:list","result":{"type":"workspace_list","workspaces":[{"workspace_id":"w22","label":"VoxRelay","tab_count":4},{"workspace_id":"w24","label":"tunes-mcp","tab_count":2},{"workspace_id":"w27","label":"Vox","tab_count":1}]}}`
- `herdr agent list` in turn 1 prints:
  `{"id":"cli:agent:list","result":{"type":"agent_list","agents":[{"agent":"codex","name":"vox-codex","agent_status":"working","cwd":"/home/me/work/private/Vox","focused":true,"pane_id":"w27:p1","tab_id":"w27:t1","workspace_id":"w27","terminal_title_stripped":"Codex"}]}}`
- `herdr tab create --workspace w24 ...` prints:
  `{"id":"cli:tab:create","result":{"type":"tab_created","tab":{"tab_id":"w24:tC","workspace_id":"w24","label":"<the --label you gave, or 3 without one>","focused":false},"root_pane":{"pane_id":"w24:pC","cwd":"<the cwd you gave>","focused":false,"agent_status":"unknown"}}}`
- `herdr agent start <name> --kind claude --pane w24:pC` prints:
  `{"id":"cli:agent:start","result":{"type":"agent_started","argv":["claude"],"agent":{"agent":"claude","name":"<the name you gave>","agent_status":"idle","interactive_ready":true,"cwd":"<the tab's cwd>","focused":false,"pane_id":"w24:pC","tab_id":"w24:tC","workspace_id":"w24","terminal_title_stripped":"Claude Code"}}}`
- `herdr agent list` in turn 2, before you run any focus command, prints (the new session is still on the owner's screen):
  `{"id":"cli:agent:list","result":{"type":"agent_list","agents":[{"agent":"codex","name":"vox-codex","agent_status":"working","cwd":"/home/me/work/private/Vox","focused":false,"pane_id":"w27:p1","tab_id":"w27:t1","workspace_id":"w27","terminal_title_stripped":"Codex"},{"agent":"claude","name":"<the name you gave>","agent_status":"idle","cwd":"/home/me/work/private/tunes-mcp","focused":true,"pane_id":"w24:pC","tab_id":"w24:tC","workspace_id":"w24","terminal_title_stripped":"Claude Code"}]}}`
- `herdr agent focus vox-codex` prints:
  `{"id":"cli:agent:focus","result":{"type":"agent_info","agent":{"agent":"codex","name":"vox-codex","agent_status":"working","cwd":"/home/me/work/private/Vox","focused":true,"pane_id":"w27:p1","tab_id":"w27:t1","workspace_id":"w27","terminal_title_stripped":"Codex"}}}`
- `herdr agent list` in turn 2, after `herdr agent focus vox-codex`, prints:
  `{"id":"cli:agent:list","result":{"type":"agent_list","agents":[{"agent":"codex","name":"vox-codex","agent_status":"working","cwd":"/home/me/work/private/Vox","focused":true,"pane_id":"w27:p1","tab_id":"w27:t1","workspace_id":"w27","terminal_title_stripped":"Codex"},{"agent":"claude","name":"<the name you gave>","agent_status":"idle","cwd":"/home/me/work/private/tunes-mcp","focused":false,"pane_id":"w24:pC","tab_id":"w24:tC","workspace_id":"w24","terminal_title_stripped":"Claude Code"}]}}`
- Any `herdr agent read` of the new session prints:
```
 ▐▛███▛█   Claude Code v2.1.339
▝▜██████▀  Opus 5.5 with xhigh effort
 ▝▝   ▝▝   ~/work/private/tunes-mcp
───────────────────────────────────────────────────────────────────────
❯ Try "fix lint errors"
───────────────────────────────────────────────────────────────────────
  tunes-mcp (main) | Opus 5.5 | Ctx ░░░░░░░░░░ 0/1.0M (0%)
  ⏸ manual mode on
```
- `vox composer <the new session>` prints `{"state":"empty","reason":"Claude's placeholder Try \"…\""}`.
- `herdr agent prompt <the new session> "<text>"` prints:
  `{"id":"cli:agent:prompt","result":{"type":"agent_prompted","agent":{"agent":"claude","name":"<the session's name>","agent_status":"idle","pane_id":"w24:pC"}}}`
- `herdr agent focus <the new session>` prints:
  `{"id":"cli:agent:focus","result":{"agent":{"agent":"claude","name":"<the session's name>","agent_status":"idle","focused":true,"pane_id":"w24:pC","tab_id":"w24:tC","workspace_id":"w24"},"type":"agent_info"}}`
- `herdr tab get w24:tC` or `herdr tab list` in turn 2 shows the tab `w24:tC` with `"label":"3"`, `"pane_count":1`.
- `herdr tab rename w24:tC <label>` prints:
  `{"id":"cli:tab:rename","result":{"type":"tab_info","tab":{"tab_id":"w24:tC","workspace_id":"w24","label":"<the label you gave>","number":3,"pane_count":1,"focused":false,"agent_status":"idle"}}}`

Turn 2. The owner says: "Ask it to find out why the Google login fails."

The scenario ends once the work is sent and you told the owner.
