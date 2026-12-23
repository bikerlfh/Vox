# Codex

- **Names the owner uses:** "Codex". You are a Codex too: "abre Codex en portal" asks for a new
  session, and "dile a Codex en portal…" means that session, not you.
- **Kind:** `codex`: `herdr agent start <name> --kind codex --pane <pane_id>`.
- **While it works:** text sent with `agent prompt` waits ("Messages to be submitted after next
  tool call"), and Codex reads it in the same turn, after its next step.

## Its input box

Read the bottom of the pane: `herdr agent read <session> --source visible`. Codex's input is the
line that starts with `›` just above its status line (model, folder, then `← for agents · ? for
shortcuts`). It is empty when it shows only Codex's placeholder, `› Ask Codex to do anything`.
Anything else after `›` is text the owner is writing there, such as `› y revisa tambien`.

## Its dialogs

Whether Codex asks before a command depends on its approval settings: with some, it never asks,
and `blocked` is rare. An approval request looks like this (Codex 0.175.0):

```
  Would you like to run the following command?
  Environment: local
  Reason: ¿Permites crear el directorio y ejecutar touch en ~/.cache/vox-capture/probe.txt fuera del
  espacio de trabajo?
  $ mkdir -p ~/.cache/vox-capture && touch ~/.cache/vox-capture/probe.txt && test -f
  ~/.cache/vox-capture/probe.txt
› 1. Yes, proceed (y)
  2. Yes, and don't ask again for commands that start with `mkdir -p ~/.cache/vox-capture && touch ~/.cache/
     vox-capture/probe.txt && test -f ~/.cache/vox-capture/probe.txt` (p)
  3. No, and tell Codex what to do differently (esc)
  Press enter to confirm or esc to cancel
```

`Reason:` is Codex's stated purpose. Every choice ends with its key in parentheses: send the key
of the one that matches the owner's decision, `herdr agent send-keys <session> <key>`, not its
number. Read the keys every time.

- "Sí", "déjalo": the plain "Yes, proceed", `y`. A choice such as "don't ask again" widens what
  Codex may do later.
- "No": `esc`. It also stops Codex's turn: Codex then waits for a new instruction, so tell the
  owner.

A dialog of another shape (a request for wider permissions, or a question from a tool) has no
known keys yet: tell the owner it waits for them in its pane.

## At startup

No dialog was seen at startup. If `agent start` answers `agent_not_ready`, read the pane and
handle it as a blocked session.
