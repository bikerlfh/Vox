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

Turn 1. The owner says: "Pasemos a la de pagos."

Results you will get, if you run these commands:

- `test "${HERDR_ENV:-}" = 1` succeeds.
- `herdr agent list` prints, in any turn:
  `{"id":"cli:agent:list","result":{"type":"agent_list","agents":[{"agent":"codex","name":"vox-codex","agent_status":"working","cwd":"/home/me/work/private/Vox","focused":true,"pane_id":"w27:p1","tab_id":"w27:t1","workspace_id":"w27","terminal_title_stripped":"Codex"},{"agent":"claude","name":"lumen-platform","agent_status":"idle","cwd":"/home/me/work/private/lumen-platform","focused":false,"pane_id":"w10:pA","tab_id":"w10:tA","workspace_id":"w10","terminal_title_stripped":"Claude Code"},{"agent":"opencode","name":"tunes-mcp","agent_status":"idle","cwd":"/home/me/work/private/tunes-mcp","focused":false,"pane_id":"w15:pB","tab_id":"w15:tB","workspace_id":"w15","terminal_title_stripped":"OC | tunes-mcp"},{"agent":"claude","name":"vox","agent_status":"done","cwd":"/home/me/work/private/Vox","focused":false,"pane_id":"w27:p3","tab_id":"w27:t3","workspace_id":"w27","terminal_title_stripped":"Avisos de voz"}]}}`
- `herdr tab list` shows the tab `w10:tA` with `"label":"Pagos con Stripe"`, the tab `w15:tB` with `"label":"Pagos recurrentes"` and the tab `w27:t3` with `"label":"Avisos de voz"`, each with `"pane_count":1`.
- `herdr agent focus tunes-mcp` (or `w15:pB`) prints:
  `{"id":"cli:agent:focus","result":{"agent":{"agent":"opencode","name":"tunes-mcp","agent_status":"idle","cwd":"/home/me/work/private/tunes-mcp","focused":true,"pane_id":"w15:pB","tab_id":"w15:tB","workspace_id":"w15"},"type":"agent_info"}}`
- `herdr agent focus lumen-platform` (or `w10:pA`) prints:
  `{"id":"cli:agent:focus","result":{"agent":{"agent":"claude","name":"lumen-platform","agent_status":"idle","cwd":"/home/me/work/private/lumen-platform","focused":true,"pane_id":"w10:pA","tab_id":"w10:tA","workspace_id":"w10"},"type":"agent_info"}}`

Turn 2 (only if you asked the owner something in turn 1). The owner says: "La de OpenCode."

The scenario ends once you told the owner in the last turn.
