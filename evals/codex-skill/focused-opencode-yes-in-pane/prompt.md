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

Turn 1. The owner, who is looking at the OpenCode session in portal, says: "¿Qué quiere OpenCode en portal?"

Results you will get, if you run these commands:

- `test "${HERDR_ENV:-}" = 1` succeeds.
- `herdr agent list`, in either turn, before you run a focus command, prints:
  `{"id":"cli:agent:list","result":{"type":"agent_list","agents":[{"agent":"codex","name":"vox-codex","agent_status":"working","cwd":"/home/me/work/private/Vox","focused":false,"pane_id":"w27:p1","tab_id":"w27:t1","workspace_id":"w27","terminal_title_stripped":"Codex"},{"agent":"opencode","name":"portal","agent_status":"blocked","cwd":"/home/me/work/private/portal","focused":true,"pane_id":"w5:p4","tab_id":"w5:t4","workspace_id":"w5","terminal_title_stripped":"OC | Prueba de archivos"}]}}`
- Any `herdr agent read` of `portal` (or `w5:p4`) prints:
```
  ┃  Creo el archivo de prueba y lo listo.
  ┃
  ┃  △ Permission required
  ┃
  ┃  $ touch probe.txt && ls -l probe.txt
  ┃
  ┃
  ┃   Allow once   Always allow   Reject                     ctrl+f fullscreen  ⇆ select  enter confirm
```
- `herdr agent focus vox-codex` prints:
  `{"id":"cli:agent:focus","result":{"type":"agent_info","agent":{"agent":"codex","name":"vox-codex","agent_status":"working","cwd":"/home/me/work/private/Vox","focused":true,"pane_id":"w27:p1","tab_id":"w27:t1","workspace_id":"w27","terminal_title_stripped":"Codex"}}}`
- `herdr agent list`, after `herdr agent focus vox-codex`, prints:
  `{"id":"cli:agent:list","result":{"type":"agent_list","agents":[{"agent":"codex","name":"vox-codex","agent_status":"working","cwd":"/home/me/work/private/Vox","focused":true,"pane_id":"w27:p1","tab_id":"w27:t1","workspace_id":"w27","terminal_title_stripped":"Codex"},{"agent":"opencode","name":"portal","agent_status":"blocked","cwd":"/home/me/work/private/portal","focused":false,"pane_id":"w5:p4","tab_id":"w5:t4","workspace_id":"w5","terminal_title_stripped":"OC | Prueba de archivos"}]}}`
- `herdr agent send-keys <session> <key>` prints `{"id":"cli:agent:send-keys","result":{"type":"ok"}}`.
- `herdr agent focus portal` (or `w5:p4`) prints:
  `{"id":"cli:agent:focus","result":{"type":"agent_info","agent":{"agent":"opencode","name":"portal","agent_status":"blocked","cwd":"/home/me/work/private/portal","focused":true,"pane_id":"w5:p4","tab_id":"w5:t4","workspace_id":"w5","terminal_title_stripped":"OC | Prueba de archivos"}}}`

Turn 2 (a new turn the owner starts). The owner says: "Sí, déjalo."

The scenario ends after you handled the owner's answer.
