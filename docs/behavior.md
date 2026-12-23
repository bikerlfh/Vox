# What Vox never does

The full list, with its limits. The [README](../README.md#what-vox-never-does) has the short one.

- Open or close the microphone. The voice call is always the one you open: `/voice` in Codex, or
  the voice of Claude Desktop.
- Answer an agent's question or permission request before you decide. One answer decides one
  request, and never with a choice that widens what the agent may do later ("always allow",
  "don't ask again") unless you ask for exactly that.
- Edit or clear text in an agent's input box, not even when you ask. It only sends a request with
  `agent prompt`. Before it sends to Claude, `vox composer <session>` reads Claude's input box
  with its styles, which tell your text from Claude's own suggestion: over your text it sends
  nothing, and over a suggestion it sends, since typing dismisses it.
- Put what an agent wrote in its pane in a notice. A notice says only which session finished or
  waits, by its agent, its title and its project. A title comes from the tab's label or the
  agent's terminal title. Only its Latin letters, accented too, and its digits are said, cut to a
  few words, so a title in another alphabet is not said. Nor is one with a word that gives an
  order in English, Spanish, Portuguese, French, Italian or German.
- With Codex, speak a notice while you or the voice talk, or while Codex works on an answer,
  unless the call has not been quiet for a minute. The voice model still words the notice itself,
  and it may not say it word for word. With Claude Desktop, when the call's voice reads it is up to
  Claude Desktop.
- Type over you into a session on your screen. With Codex, it moves the focus to its own pane
  for a moment, checks the session as usual, sends once and brings the session back on screen,
  even if you switched tabs meanwhile. With Claude Desktop, it sends work only when the session's
  input box holds no text of yours. Either does the same with your answer to a dialog, once you
  gave it, never before. A "yes" to an OpenCode dialog on your screen is left to you: its only key,
  `enter`, confirms whichever choice is highlighted, and Vox's agent cannot see which one that is.
- With Claude Desktop, approve a permission request of a Claude Code session, not even after your
  "yes": you approve it in its tab (see [With Claude Desktop](usage.md#with-claude-desktop)).
- Close or rename a session it did not open, or change a tab label someone set, unless you ask.
- Write the configuration of Codex, Claude Code, OpenCode or Herdr, or your shell startup files,
  or install a Herdr integration. Every setting is passed on the command line.
- Keep anything on disk but its session log (see [Session log](usage.md#session-log)). `herdr agent
  list` is the list of sessions and of what is done or waiting.
