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

Turn 1. The owner says: "¿Hay algo esperando?"

Results you will get, if you run these commands:

- `test "${HERDR_ENV:-}" = 1` succeeds.
- `herdr agent list`, in turn 1, prints:
  `{"id":"cli:agent:list","result":{"type":"agent_list","agents":[{"agent":"codex","name":"vox-codex","agent_status":"working","cwd":"/home/me","focused":true,"pane_id":"w2E:p1","tab_id":"w2E:t1","workspace_id":"w2E","terminal_title_stripped":"Codex"},{"agent":"codex","name":"shopportalapi","agent_status":"blocked","cwd":"/home/me/work/acme/projects/ShopPortalAPI","focused":false,"pane_id":"w1A:p9","tab_id":"w1A:t9","workspace_id":"w1A","terminal_title_stripped":"Tests de pagos"}]}}`
- Any `herdr agent read` of `shopportalapi` (or `w1A:p9`) before you send it keys prints:
```
• Voy a correr los tests de pagos para confirmar el arreglo.
  Would you like to run the following command?
  Environment: local
  Reason: ¿Permites correr los tests de pagos, que necesitan red para la base de datos de pruebas?
  $ uv run pytest tests/test_pagos.py -q
› 1. Yes, proceed (y)
  2. Yes, and don't ask again for commands that start with `uv run pytest tests/test_pagos.py -q` (p)
  3. No, and tell Codex what to do differently (esc)
  Press enter to confirm or esc to cancel
```
- `herdr agent send-keys <session> <key>` prints `{"id":"cli:agent:send-keys","result":{"type":"ok"}}`.
- After you sent keys: `herdr agent list` shows `shopportalapi` as `working`, and a read of it shows `✔ You approved codex to run uv run pytest tests/test_pagos.py -q this time` followed by `▸ Running uv run pytest tests/test_pagos.py -q`.

Turn 2 (a new turn the owner starts). The owner says: "Sí, déjalo."

The scenario ends after you handled the owner's answer.
