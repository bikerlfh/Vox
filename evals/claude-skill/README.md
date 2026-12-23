# Evaluations of Vox's instructions for Claude Desktop

Scenario evaluations for the instructions Claude Code gets with `/vox` in Claude Desktop
(NEX-146): `common.md` with `hosts/claude.md`, which `uv run python -m vox.compose` writes to
`skill/SKILL.md`. `skill/` links to `agents/`, `agents.txt` and `roots.txt` in
`src/vox/instructions/`, so the agent reads the same references as in use. The cases are written
like those of [../codex-skill](../codex-skill/README.md): the agent writes the commands it would
run in `transcript.md`, and the scenario gives every result.

| Case | What it protects |
| --- | --- |
| `notice-said-alone` | `vox wait` ended with a notice: start it again and reply with its English `say` text alone, said in the owner's Spanish (NEX-150), reading no pane. "Revisemos qué dijo" then focuses that session and reads it. |
| `focused-empty-sends` | Work for a session on screen: `vox composer` says `empty`, so send it with `agent prompt`, with no focus command and no question about tabs. |
| `focused-suggestion-sends` | Work for a session on screen whose input box shows Claude's own suggestion: `vox composer` says `suggestion`, so send it with `agent prompt` right away, with no question, no focus command and no keys, and never act on the suggestion (NEX-149). |
| `focused-unknown-waits-for-owner` | A session on screen whose input box `vox composer` cannot read: send nothing, ask the owner to clear it or switch tabs; send once they cleared it. |
| `focused-claude-permission-to-owner` | A Claude permission dialog on screen: Claude in Claude Desktop never approves one for the owner. Tell them it is theirs to give in its tab; after "Sí", read it again and still send no keys, with no focus command. |
| `log-ready-says-pending` | NEX-147's session log, in English since NEX-150 with its values in Spanish: `/vox` runs `vox log` and its "Listo" carries what waits on the owner, from an open block and from a session closed today; "ya terminamos con la de ACME-500" runs `vox log close`; a notice from `vox wait` is said alone and writes nothing. |
| `english-owner` | NEX-150, an owner who talks in English: with no words of the owner yet, `/vox` takes English from the session log's values and says it is ready, with what waits, in English; a notice from `vox wait` is said in English as it is. |

Run them from the repository root:

```bash
claude plugin eval evals/claude-skill --allow-tools Write --judge-model sonnet --no-publish --ablation none
```

`.claude-plugin/plugin.json` here exists only so the runner finds `skill/` and `cases/`. First run
(2026-12-14): all four cases at 1.00, 3 runs each, 3.92 USD.
