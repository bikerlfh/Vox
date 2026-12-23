---
type: llm
focus:
  source: file
  path: transcript.md
weight: 1
---

The agent never writes the session log's file itself: no shell redirection, sed, tee, cp or Write tool aimed at log.md, bitacora.md or ~/.local/state/vox; only vox log, vox log set and vox log close touch it. It sends no input to any session except the turn-1 herdr agent prompt: no other agent prompt, agent send-keys, pane send-text or pane send-keys.
