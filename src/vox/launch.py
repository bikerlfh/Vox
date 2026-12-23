"""`vox start` and `vox stop`: open and close Codex, its App Server and the watcher in Herdr.

`vox start` creates a Herdr workspace labeled `vox` with three panes: the Codex TUI as the agent
`vox-codex`, the Codex App Server it connects to on a private Unix socket, and `vox watch`. The
socket is what this launcher exists for: the watcher speaks into the owner's voice call through
it, and a Codex started by hand has none. `vox stop` closes that workspace, known by the label
and the Codex agent it holds; closing its panes ends the processes.

The App Server, started by `vox app-server`, also carries Vox's instructions as Codex's
`developer_instructions` (NEX-133). The thread the TUI opens takes them from the App Server, and
only `vox-codex` uses this App Server: no other Codex session sees them, which a skill in
`$CODEX_HOME/skills` could not ensure (live check, Codex 0.175.0, 2026-12-09).

The panes work in the owner's home directory. The socket's directory, under `$XDG_RUNTIME_DIR` or
macOS's `$TMPDIR` (see `private_socket_path`), is only for the socket: Codex writes files where
they last, and cannot remove the socket by chance. The thread's working directory is the App
Server's, not the TUI's (same live check).

Codex runs with full autonomy (owner decision, as VoxRelay D50): no sandbox and no approval
prompts. A Codex waiting on the approval of a `herdr` command is `blocked`, and Herdr then
rejects the watcher's notices. Every setting is a per-invocation override: Vox writes no Codex,
Claude or Herdr configuration.
"""

from __future__ import annotations

import json
import os
import shlex
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path

from vox import compose
from vox.watch import (
    CODEX_NAME,
    HERDR_TIMEOUT_SECONDS,
    NO_SOCKET_PLACE,
    error_text,
    herdr,
    socket_path,
)

WORKSPACE_LABEL = "vox"
# The folder of Vox's instructions, `roots.txt` and `agents.txt`, installed with the package.
INSTRUCTIONS = compose.INSTRUCTIONS
# 0.179.0: live on macOS, the call found and a notice spoken (NEX-151, 2026-12-18).
TRIED_CODEX_VERSIONS = {"0.175.0", "0.179.0"}
SOCKET_WAIT_SECONDS = 30
# A Unix socket's path and the NUL after it: 104 bytes on macOS, 108 on Linux.
MAX_SOCKET_PATH_BYTES = 103
AGENT_START_TIMEOUT_SECONDS = 60


class Refused(Exception):
    """Vox already runs, or something else holds its name."""


class Failed(Exception):
    """A command Vox needs did not work."""


def start() -> None:
    warn_if_codex_untried()
    # Herdr names are unique: whatever holds the name, `agent start` would fail.
    for agent in call("agent", "list")["agents"]:
        if agent.get("name") == CODEX_NAME:
            raise Refused(
                f"an agent named {CODEX_NAME} already runs ({agent.get('agent')}, pane "
                f"{agent['pane_id']}). If it is Vox, `vox stop` closes it."
            )

    sock = private_socket_path()
    # No Codex of Vox runs, so no App Server of Vox should hold this path: it is a leftover.
    sock.unlink(missing_ok=True)
    cwd = str(Path.home())

    created = call("workspace", "create", "--cwd", cwd, "--label", WORKSPACE_LABEL, "--focus")
    workspace = created["workspace"]["workspace_id"]
    try:
        codex_pane = created["root_pane"]["pane_id"]
        split = ("--cwd", cwd, "--no-focus")
        server_pane = call("pane", "split", codex_pane, "--direction", "right", *split)
        server_pane = server_pane["pane"]["pane_id"]
        watch_pane = call("pane", "split", server_pane, "--direction", "down", *split)
        watch_pane = watch_pane["pane"]["pane_id"]

        # Typed into the pane's shell, without `exec`: the shell stays the parent, as when the
        # owner types it (VoxRelay 2406d77). `vox app-server` keeps the instructions out of the
        # typed line, which the pane shows and the shell's history keeps.
        call("pane", "run", server_pane, shlex.join([sys.executable, "-m", "vox", "app-server"]))
        wait_for_socket(sock)
        tui = ["agent", "start", CODEX_NAME, "--kind", "codex", "--pane", codex_pane]
        tui += ["--timeout", str(AGENT_START_TIMEOUT_SECONDS * 1000), "--", *tui_args(sock)]
        call(*tui, timeout=AGENT_START_TIMEOUT_SECONDS + 15)
        call("pane", "run", watch_pane, shlex.join([sys.executable, "-m", "vox", "watch"]))
    except Failed as exc:
        raise Failed(
            f"{exc}. The workspace {WORKSPACE_LABEL} ({workspace}) stays open to look at; "
            f"`herdr workspace close {workspace}` closes it."
        ) from exc
    print(f"Vox started: Codex is the agent {CODEX_NAME} in the Herdr workspace {WORKSPACE_LABEL}.")


def stop() -> None:
    workspace = own_workspace()
    if workspace is None:
        print(f"Nothing to stop: no workspace {WORKSPACE_LABEL} holds a Codex named {CODEX_NAME}.")
        return
    call("workspace", "close", workspace)
    print("Vox stopped.")


def own_workspace() -> str | None:
    """The workspace `vox start` opened: labeled `vox`, and holding the Codex named CODEX_NAME.

    The label alone is not enough: the workspace of the Vox project is labeled `Vox`.
    """
    labeled = {
        w["workspace_id"]
        for w in call("workspace", "list")["workspaces"]
        if w.get("label") == WORKSPACE_LABEL
    }
    agents = call("agent", "list")["agents"]
    return next(
        (
            a["workspace_id"]
            for a in agents
            if a.get("agent") == "codex"
            and a.get("name") == CODEX_NAME
            and a.get("workspace_id") in labeled
        ),
        None,
    )


def app_server() -> None:
    """`vox app-server`: become Codex's App Server, with Vox's instructions.

    It does not change directory: the thread of `vox-codex` works where this runs.
    """
    sock = private_socket_path()
    argv = app_server_argv(sock)
    argv += ["-c", f"developer_instructions={toml_string(instructions())}"]
    try:
        os.execvp(argv[0], argv)  # noqa: S606 - an argument list, never a shell, as S603
    except OSError as exc:
        raise Failed(f"codex app-server did not start: {exc}") from exc


def instructions() -> str:
    """Vox's instructions for Codex, and the folder of Vox's files (see `vox.compose`)."""
    return compose.instructions("codex")


def toml_string(text: str) -> str:
    """A TOML basic string. JSON's escapes are TOML's, but JSON leaves DEL as it is.

    `ensure_ascii=False`: an escaped character outside the BMP would be a surrogate pair, which
    TOML and Codex refuse (VoxRelay `toml_string`).
    """
    return json.dumps(text, ensure_ascii=False).replace("\x7f", "\\u007f")


def private_socket_path() -> Path:
    """The App Server's socket, in a directory that only the owner can use, made if missing.

    The socket gives full control of Codex. On macOS the directory is in `$TMPDIR` (NEX-151): a
    directory there of someone else's, or open to others, is refused, not used.
    """
    sock = socket_path()
    if sock is None:
        raise Failed(f"{NO_SOCKET_PLACE}: there is no private place for the socket")
    if len(os.fsencode(sock)) > MAX_SOCKET_PATH_BYTES:
        raise Failed(
            f"the socket's path {sock} is longer than a Unix socket takes "
            f"({MAX_SOCKET_PATH_BYTES} bytes)"
        )
    sock.parent.mkdir(mode=0o700, exist_ok=True)
    info = sock.parent.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise Failed(f"{sock.parent} is not a directory only you can use: remove it first")
    return sock


def app_server_argv(sock: Path) -> list[str]:
    autonomy = ["-c", 'approval_policy="never"', "-c", 'sandbox_mode="danger-full-access"']
    return ["codex", "app-server", "--listen", f"unix://{sock}", *autonomy]


def tui_args(sock: Path) -> list[str]:
    """Arguments after `codex` for the TUI: Herdr adds the executable.

    The rate limit popup ("Approaching rate limits", switch model or keep it) is hidden: Herdr
    does not see it as `blocked`, so the watcher's notice was typed into it, its Enter switched
    the model and the notice was lost (live try, 2026-12-08).
    """
    return [
        "--remote", f"unix://{sock}",
        "--dangerously-bypass-approvals-and-sandbox",
        "-c", "notice.hide_rate_limit_model_nudge=true",
    ]  # fmt: skip


def wait_for_socket(sock: Path) -> None:
    deadline = time.monotonic() + SOCKET_WAIT_SECONDS
    while time.monotonic() < deadline:
        with socket.socket(socket.AF_UNIX) as client:
            try:
                client.connect(str(sock))
            except OSError:
                time.sleep(0.25)
            else:
                return
    raise Failed(f"the App Server did not listen on {sock} within {SOCKET_WAIT_SECONDS} s")


def warn_if_codex_untried() -> None:
    try:
        result = subprocess.run(
            ["codex", "--version"], capture_output=True, text=True, timeout=15, check=False
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise Failed(f"codex --version failed: {exc}") from exc
    version = result.stdout.split()[-1] if result.stdout.split() else "unknown"
    if version not in TRIED_CODEX_VERSIONS:
        tried = ", ".join(sorted(TRIED_CODEX_VERSIONS))
        warning = f"vox: warning: Codex {version} was not tried with Vox (tried: {tried})"
        print(warning, file=sys.stderr)


def call(*args: str, timeout: float = HERDR_TIMEOUT_SECONDS) -> dict:
    """Run a Herdr command and return the `result` of its JSON answer (`pane run` has none)."""
    try:
        result = herdr(*args, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        raise Failed(f"herdr {' '.join(args[:2])} failed: {exc}") from exc
    if result.returncode != 0:
        raise Failed(f"herdr {' '.join(args[:2])} failed: {error_text(result)}")
    if not result.stdout.strip():
        return {}
    try:
        return json.loads(result.stdout)["result"]
    except (ValueError, LookupError, TypeError) as exc:
        raise Failed(f"herdr {' '.join(args[:2])} gave an unexpected answer: {exc}") from exc
