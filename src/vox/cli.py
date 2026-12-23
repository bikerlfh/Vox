"""Command line.

vox start    Open Codex, its App Server and the watcher in a Herdr workspace labeled `vox`
vox stop     Close that workspace
vox watch    Tell the Codex agent named `vox-codex` when an agent's session finishes or waits
vox app-server  Codex's App Server with Vox's instructions; `vox start` runs it in its pane
vox composer <session>  What a Claude session's input box holds, as one JSON line (NEX-137)
vox wait [--timeout S]  Wait until a session finishes or waits, print it as one JSON line (NEX-145)
vox instructions <host>  Vox's instructions for a host, `codex` or `claude` (NEX-146)
vox log      Print Vox's session log, checked against Herdr (NEX-147, NEX-150)
vox log set <session> [--task T] [--progress P] [--pending X]  Write a session's block
vox log close <session>  Move a session's block to "Closed today": the owner finished it

Exit status: 0 success, 1 error, 2 refused (Vox already runs, not a Claude session, a session
`vox log` does not take, a value too long, or a usage error), 3 `vox wait` timed out with nothing
to tell.
"""

from __future__ import annotations

import argparse
import json
import sys

from vox import compose, composer, launch, log, wait, watch


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vox")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("start", help="open Codex, its App Server and the watcher in Herdr")
    commands.add_parser("stop", help="close what `vox start` opened")
    commands.add_parser("watch", help="tell Codex when an agent's session finishes or waits")
    commands.add_parser("app-server", help="run Codex's App Server for `vox start`")
    check = commands.add_parser("composer", help="what a Claude session's input box holds")
    check.add_argument("session", help="the agent's name or pane id")
    waiting = commands.add_parser("wait", help="wait until a session finishes or waits, say it")
    waiting.add_argument("--timeout", type=float, help="give up after this many seconds")
    told = commands.add_parser("instructions", help="Vox's instructions for a host")
    told.add_argument("host", choices=["codex", "claude"], help="who drives Herdr with them")
    kept = commands.add_parser("log", help="Vox's log of the sessions it handles")
    actions = kept.add_subparsers(dest="action")
    written = actions.add_parser("set", help="create or update a session's block")
    written.add_argument("session", help="the agent's name or pane id")
    written.add_argument("--task", help="what the session was asked")
    written.add_argument("--progress", help="how far it got, in one sentence")
    written.add_argument("--pending", help="what waits on the owner or on others; '' clears it")
    closed = actions.add_parser("close", help="the owner finished this session's work")
    closed.add_argument("session", help="the agent's name or pane id")
    args = parser.parse_args(argv)
    command = args.command
    try:
        if command == "start":
            launch.start()
        elif command == "stop":
            launch.stop()
        elif command == "app-server":
            launch.app_server()
        elif command == "composer":
            state, reason = composer.check(args.session)
            print(json.dumps({"state": state, "reason": reason}, ensure_ascii=False))
        elif command == "instructions":
            print(compose.instructions(args.host), end="")
        elif command == "log":
            run_log(args)
        elif command == "wait":
            if not wait.wait(args.timeout):
                return 3
        else:
            watch.watch()
    except (launch.Refused, composer.NotClaude, log.Refused) as exc:
        print(f"vox: refused: {exc}", file=sys.stderr)
        return 2
    except (launch.Failed, composer.HerdrFailed, wait.Failed, log.Failed) as exc:
        print(f"vox: error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


def run_log(args: argparse.Namespace) -> None:
    if args.action == "set":
        log.set_session(args.session, task=args.task, progress=args.progress, pending=args.pending)
    elif args.action == "close":
        log.close_session(args.session)
    else:
        print(log.show(), end="")
