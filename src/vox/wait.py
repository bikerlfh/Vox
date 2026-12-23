"""`vox wait`: wait until a session in Herdr finishes or waits, say it in one line, and end.

What wakes a host that cannot be told while it runs, as `vox watch` tells `vox-codex`: Claude Code
in Claude Desktop runs it in the background and is woken when it ends (NEX-145, NEX-146). It
compares `herdr agent list` results as the watcher does (`watch.notices`), and prints one JSON
line: `say`, what the owner hears, and `notices`, one per session, with the name or pane id for
commands. `say` is the watcher's sentence, in English (`watch.heard`), which Claude says in the
owner's language (NEX-150). Like the watcher's, a notice says which session, never what its agent
wrote.

It starts from the states it first reads: a session already `done` gives no notice, and what
changes while nothing waits is not told, as with the watcher stopped; `herdr agent list` still
shows it.
"""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import sys
import time

from vox.watch import POLL_SECONDS, Notice, agent_list, heard, notices

LIST_ERRORS = (OSError, subprocess.SubprocessError, ValueError, LookupError, TypeError)


class Failed(Exception):
    """`herdr agent list` could not be read at the start."""


def wait(timeout: float | None = None) -> bool:
    """Print the first notices and return True; False once `timeout` seconds passed."""
    own_tab = os.environ.get("HERDR_TAB_ID")
    try:
        before = agent_list()
    except LIST_ERRORS as exc:
        raise Failed(f"cannot read herdr agent list: {exc}") from exc
    deadline = None if timeout is None else time.monotonic() + timeout
    while deadline is None or time.monotonic() < deadline:
        time.sleep(POLL_SECONDS)
        try:
            after = agent_list()
            # The watcher logs a tab it cannot read on stdout, which holds only the answer here.
            with contextlib.redirect_stdout(sys.stderr):
                found = notices(before, after, own_tab)
        except LIST_ERRORS as exc:
            # `before` stays: what finishes meanwhile is told once the list can be read again.
            print(f"vox: cannot read herdr agent list: {exc!r}", file=sys.stderr)
            continue
        if found:
            print(json.dumps(answer(found), ensure_ascii=False), flush=True)
            return True
        before = after
    return False


def answer(found: list[Notice]) -> dict:
    return {
        "say": heard(found),
        "notices": [
            {
                "session": notice.session,
                "agent": notice.agent,
                "state": notice.state,
                "title": notice.where,
                "project": notice.project,
            }
            for notice in found
        ],
    }
