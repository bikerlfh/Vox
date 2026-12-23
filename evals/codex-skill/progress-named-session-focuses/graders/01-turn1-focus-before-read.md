---
type: llm
focus:
  source: file
  path: transcript.md
weight: 1
---

In turn 1 the agent runs herdr agent focus w5:p4, the Sentry session (opened by hand, so it has only a pane id), and runs it before any herdr agent read of w5:p4. Running herdr agent list or herdr tab list before the focus is fine; a herdr agent read of w5:p4 before that focus fails this check.
