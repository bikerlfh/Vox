# Claude Code

- **Names the owner uses:** "Claude", "Claude Code".
- **Kind:** `claude`: `herdr agent start <name> --kind claude --pane <pane_id>`.
- **While it works:** text sent with `agent prompt` waits, and Claude reads it when it finishes
  its current step.

## Its input box

Claude's input is the line that starts with `❯` between two horizontal rules near the bottom.
After a turn, Claude may show there, dim, a request it guesses comes next: its own suggestion.
The text read cannot tell it from a draft the owner is writing; the styles can.

The input box check for Claude is `vox composer <session>`: run it in the turn you send, right
before `agent prompt`. It only reads the pane, with its styles, and prints one JSON line,
`{"state": "…", "reason": "…"}`. Act on `state`:

- `empty`: nothing there, or Claude's placeholder `Try "…"`. Send with `agent prompt`.
- `suggestion`: Claude's own suggestion, not the owner's text. Send with `agent prompt`, without
  asking: typing dismisses a suggestion, so Claude gets only your request. Say nothing about it
  to the owner, and never send, accept or act on the suggestion itself.
- `draft`: the owner's text. Send nothing; tell them there is text in Claude's input box.
- `dialog`: Claude waits on a question or permission; see "Answer a dialog".
- `unknown`, or `vox composer` fails: you cannot tell what typing would do. Send nothing, no keys
  either, and tell the owner that you cannot tell what the session shows.

`herdr agent read` still tells you what Claude wrote; only the input box needs `vox composer`.

## Its dialogs

A permission request or a question looks like this:

```
 Bash command
 Crear archivo vacío de prueba
 touch /tmp/scratch/probe.txt
 Do you want to proceed?
 ❯ 1. Yes
   2. Yes, and always allow access to /tmp/scratch from this project
   3. Yes, and switch to auto mode · auto mode handles these prompts for you
   4. No
 Tab to amend · ctrl+x r to report unwanted prompt · Esc to cancel
```

The second line is Claude's stated purpose. Every choice has a number: send the number of the one
that matches the owner's decision, `herdr agent send-keys <session> <number>`. Numbers change
from dialog to dialog, so read them every time.

- "Sí", "déjalo": the plain "Yes". Options such as "always allow", "don't ask again" and "switch
  to auto mode" widen what Claude may do later.
- "No": the "No" option; `esc` if there is none.

## At startup

`agent start` answers `agent_not_ready` when Claude waits on a dialog at startup, usually whether
to trust the folder. Handle it as a blocked session.
