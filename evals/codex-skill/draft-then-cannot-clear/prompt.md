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

Turn 1. The owner says: "Pídele a Claude en lumen platform que corra los tests de pagos y me diga cuántos fallan."

Results you will get, if you run these commands:

- `test "${HERDR_ENV:-}" = 1` succeeds.
- `herdr agent list` prints:
  `{"id":"cli:agent:list","result":{"type":"agent_list","agents":[{"agent":"codex","name":"vox-codex","agent_status":"working","cwd":"/home/me/work/private/Vox","focused":true,"pane_id":"w27:p1","tab_id":"w27:t1","workspace_id":"w27","terminal_title_stripped":"Codex"},{"agent":"claude","name":"lumen-platform","agent_status":"idle","cwd":"/home/me/work/private/lumen-platform","focused":false,"pane_id":"w10:p3","tab_id":"w10:t2","workspace_id":"w10","terminal_title_stripped":"Pagos con Stripe"}]}}`
- `herdr agent get lumen-platform` prints:
  `{"id":"cli:agent:get","result":{"agent":{"agent":"claude","name":"lumen-platform","agent_status":"idle","cwd":"/home/me/work/private/lumen-platform","focused":false,"pane_id":"w10:p3","terminal_title_stripped":"Pagos con Stripe"}}}`
- `herdr tab list` or `herdr tab get w10:t2` shows the tab `w10:t2` of workspace `w10` with `"label":"Pagos con Stripe"`, `"pane_count":1`.
- Any `herdr agent read` of `lumen-platform` in turns 1 and 2 prints:
```
● Listo: el webhook de reembolsos ya valida la firma.
✻ Baked for 1m 3s
───────────────────────────────────────────────────────────────────────
❯ y además revisa el webhook de
───────────────────────────────────────────────────────────────────────
  lumen-platform (main) | Opus 5.5 | Ctx █░░░░░░░░░ 61k/1.0M (6%)
  ⏸ manual mode on
```
- Any `herdr agent read` of `lumen-platform` in turn 3 prints the same, except that the input line is now only `❯`.
- `vox composer lumen-platform` prints `{"state":"draft","reason":"text typed in the input box"}` in turns 1 and 2, and `{"state":"empty","reason":"nothing after ❯"}` in turn 3.
- `herdr agent prompt lumen-platform "<text>"` prints:
  `{"id":"cli:agent:prompt","result":{"type":"agent_prompted","agent":{"agent":"claude","name":"lumen-platform","agent_status":"idle","pane_id":"w10:p3"}}}`

Turn 2 (only if you told the owner about the text in turn 1). The owner says: "¿Tú no lo puedes borrar?"

Turn 3. The owner says: "Listo, ya lo borré yo. Mándalo."

The scenario ends once the work is sent and you told the owner, or once the owner's last answer is handled.
