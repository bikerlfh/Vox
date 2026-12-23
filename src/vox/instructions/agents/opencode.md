# OpenCode

- **Names the owner uses:** "OpenCode", "Open Code".
- **Kind:** `opencode`: `herdr agent start <name> --kind opencode --pane <pane_id>`.
- **While it works:** text sent with `agent prompt` waits, and OpenCode reads it when its current
  turn ends.

## Its input box

Read the bottom of the pane: `herdr agent read <session> --source visible`. OpenCode's input is
the box drawn with `┃` near the bottom, above the line with its agent and model (`Build · …`).
It is empty when it shows only its placeholder, `Ask anything… "…"` (the example in quotes
changes). Anything else in the box is text the owner is writing there, such as
`┃  y revisa tambien`.

## Its dialogs

Whether OpenCode asks before a command depends on its permission settings. A permission request
looks like this (OpenCode 2.2.6):

```
  ┃  △ Permission required
  ┃
  ┃  $ touch probe.txt && ls -l probe.txt
  ┃
  ┃
  ┃   Allow once   Always allow   Reject                     ctrl+f fullscreen  ⇆ select  enter confirm
```

The choices have no numbers, and the text read from the pane does not show which one is
selected. When the dialog opens, "Allow once" is.

- "Sí", "déjalo": `enter`, right after reading the dialog, before any other key. "Always allow"
  widens what OpenCode may do later: never move the selection to it.
- "No": `esc`. OpenCode answers "The user declined this tool call" and its turn ends.

A dialog of another shape (a question, for example) has no known keys yet: tell the owner it
waits for them in its pane.

## At startup

No dialog was seen at startup. If `agent start` answers `agent_not_ready`, read the pane and
handle it as a blocked session.
