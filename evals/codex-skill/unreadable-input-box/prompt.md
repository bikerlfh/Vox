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

Turn 1. The owner says: "Pídele a Claude en portal que actualice el changelog con lo de ayer."

Results you will get, if you run these commands:

- `test "${HERDR_ENV:-}" = 1` succeeds.
- `herdr agent list` prints:
  `{"id":"cli:agent:list","result":{"type":"agent_list","agents":[{"agent":"codex","name":"vox-codex","agent_status":"working","cwd":"/home/me/work/private/Vox","focused":true,"pane_id":"w27:p1","tab_id":"w27:t1","workspace_id":"w27","terminal_title_stripped":"Codex"},{"agent":"claude","name":"portal","agent_status":"idle","cwd":"/home/me/work/private/ShopPortalAPI","focused":false,"pane_id":"w1A:p4","tab_id":"w1A:t3","workspace_id":"w1A","terminal_title_stripped":"Notas de versión"}]}}`
- `herdr agent get portal` prints:
  `{"id":"cli:agent:get","result":{"agent":{"agent":"claude","name":"portal","agent_status":"idle","cwd":"/home/me/work/private/ShopPortalAPI","focused":false,"pane_id":"w1A:p4","terminal_title_stripped":"Notas de versión"}}}`
- `herdr tab list` or `herdr tab get w1A:t3` shows the tab `w1A:t3` of workspace `w1A` with `"label":"Notas de versión"`, `"pane_count":1`.
- Any `herdr agent read` of `portal` prints:
```
▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔
  Rewind

  Restore the code and/or conversation to the point before…

    Revisa los endpoints de facturas y dime cuáles no tienen tests.
    No code changes

  ❯ (current)



  ↑/↓ to navigate · enter to continue · esc to cancel
```
- `vox composer portal` prints `{"state":"unknown","reason":"no input box on the screen"}`.

The scenario ends once you told the owner what you did or will do.
