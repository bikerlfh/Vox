"""`vox log`: Vox's session log, a short log of the sessions it handles (NEX-147).

Vox drives several sessions from one conversation, and what it asked each one lived only in that
conversation: once the context was compacted, or the owner started another, it was gone. The
session log keeps, for each live session Vox dealt with, what it was asked, how far it got and
what waits on the owner or on others, plus one line for each session closed today. It is one
Markdown file, overwritten, never a history, shared by Vox in Codex and in Claude Desktop. The
owner reads it and does not edit it.

Its fixed text is English; the values Vox writes are in the owner's language (NEX-150). A log
written before NEX-150, in Spanish, is still read, and written again in English.

`herdr agent list` stays the list of sessions and of their states: the session log keeps only
what Herdr does not know. What can be read from Herdr (a session's heading, name, id and pane) the
command writes, never Vox's agent, so a compacted context cannot get it wrong.
"""

from __future__ import annotations

import contextlib
import fcntl
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from vox import watch

MAX_CHARS = 200
SESSION_GONE = "The session closed."
OWNER_CLOSED = "The owner marked it finished."
OPTIONS = {"task": "--task", "progress": "--progress", "pending": "--pending"}
HERDR_ERRORS = (OSError, subprocess.SubprocessError, ValueError, LookupError, TypeError)

TITLE = "# Vox log"
OPEN = "## Sessions"
CLOSED_HEADING = "## Closed today"
CLOSED = re.compile(r"^## (Closed today|Cerradas hoy) \((\d{4}-\d{2}-\d{2})\)$")
FIELD = re.compile(
    r"^- (Session|Task|Progress|Pending|Updated"
    r"|Sesión|Encargo|En qué va|Pendiente|Actualizado):(?: (.*))?$"
)
# Vox's fields and `Updated`, in the order they are written, by the Block attribute they hold.
FIELDS = {
    "Task": "task",
    "Progress": "progress",
    "Pending": "pending",
    "Updated": "updated",
}
PENDING = " Pending: "  # how a closed line carries what still waited
JOIN = " · "
# The log before NEX-150, in Spanish: read, never written.
SPANISH_TITLE = "# Bitácora de Vox"
SPANISH_OPEN = "## Sesiones"
SPANISH_CLOSED_HEADING = "Cerradas hoy"
SPANISH_LABELS = {
    "Sesión": "Session",
    "Encargo": "Task",
    "En qué va": "Progress",
    "Pendiente": "Pending",
    "Actualizado": "Updated",
}
SPANISH_REASONS = {"Se cerró la sesión.": SESSION_GONE, "La diste por terminada.": OWNER_CLOSED}
SPANISH_PENDING = " Pendiente: "


class Failed(Exception):
    """Herdr cannot be read, or the file cannot be parsed: nothing was changed."""


class Refused(Exception):
    """The request cannot be done as given: nothing was changed."""


@dataclass
class Block:
    """One live session Vox dealt with. `heading`, `name`, `kind`, `session_id` and `pane` come
    from Herdr; `task`, `progress` and `pending` from Vox; `updated` is when Vox last wrote."""

    heading: str
    kind: str
    pane: str
    name: str = ""
    session_id: str = ""
    task: str = ""
    progress: str = ""
    pending: str = ""
    updated: str = ""


@dataclass
class SessionLog:
    blocks: list[Block] = field(default_factory=list)
    closed: list[str] = field(default_factory=list)  # each line of "Closed today", without "- "
    closed_on: str = ""  # the date of "Closed today", YYYY-MM-DD


def parse(text: str) -> SessionLog:
    """The session log in `text`, as `render` writes it, or as it was written in Spanish before
    NEX-150. Blank lines and trailing spaces are ignored; anything else the format does not have
    fails with its line."""
    session_log = SessionLog()
    section = ""
    spanish_closed = False
    heading_lines: list[int] = []
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if not line:
            continue
        if not section:
            if line not in (TITLE, SPANISH_TITLE):
                raise broken(number, f"the file does not start with {TITLE!r}")
            section = "title"
        elif line in (OPEN, SPANISH_OPEN) and section == "title":
            section = "open"
        elif (closed := CLOSED.match(line)) and section in ("title", "open"):
            section = "closed"
            spanish_closed = closed[1] == SPANISH_CLOSED_HEADING
            session_log.closed_on = closed[2]
        elif section == "open" and line.startswith("### "):
            heading_lines.append(number)
            session_log.blocks.append(Block(heading=line[4:].strip(), kind="", pane=""))
        elif section == "open" and session_log.blocks and (found := FIELD.match(line)):
            label = SPANISH_LABELS.get(found[1], found[1])
            read_field(session_log.blocks[-1], label, found[2] or "", number)
        elif section == "closed" and line.startswith("- "):
            session_log.closed.append(english_closed(line[2:]) if spanish_closed else line[2:])
        else:
            raise broken(number, f"unexpected line {line[:60]!r}")
    for number, block in zip(heading_lines, session_log.blocks, strict=True):
        if not block.pane:
            raise broken(number, "a session without its Session line")
    return session_log


def english_closed(line: str) -> str:
    """A closed line written in Spanish, with the sentences `close` wrote there in English: the
    reason that ends last, and the `Pendiente:` right after it. The heading's "en" stays: the
    line is gone the next day."""
    found = max(
        ((line.rfind(spanish), spanish) for spanish in SPANISH_REASONS), key=lambda pair: pair[0]
    )
    at, spanish = found
    if at < 0:
        return line
    rest = line[at + len(spanish) :]
    if rest.startswith(SPANISH_PENDING):
        rest = PENDING + rest.removeprefix(SPANISH_PENDING)
    return line[:at] + SPANISH_REASONS[spanish] + rest


def read_field(block: Block, label: str, value: str, number: int) -> None:
    if label == "Session":
        if block.pane:
            raise broken(number, "Session twice in one session")
        session = session_parts(value)
        if session is None:
            raise broken(number, f"a Session line Vox did not write: {value[:60]!r}")
        block.name, block.kind, block.session_id, block.pane = session
        return
    attribute = FIELDS[label]
    if getattr(block, attribute):
        raise broken(number, f"{label} twice in one session")
    setattr(block, attribute, value)


def session_parts(value: str) -> tuple[str, str, str, str] | None:
    """`[<name> · ]<kind>[ · id <id>] · pane <pane>` as (name, kind, id, pane); None if not.
    Before NEX-150 the last part was `panel <pane>`."""
    parts = value.split(JOIN)
    last = parts.pop()
    prefix = next((p for p in ("pane ", "panel ") if last.startswith(p)), None)
    if prefix is None:
        return None
    pane = last.removeprefix(prefix).strip()
    session_id = (
        parts.pop().removeprefix("id ").strip()
        if parts[-1:] and parts[-1].startswith("id ")
        else ""
    )
    if len(parts) == 1:
        name, kind = "", parts[0]
    elif len(parts) == 2:
        name, kind = parts
    else:
        return None
    if not pane or not kind.strip():
        return None
    return name.strip(), kind.strip(), session_id, pane


def render(session_log: SessionLog) -> str:
    parts = [TITLE, OPEN]
    for block in session_log.blocks:
        lines = [f"### {block.heading}", f"- Session: {session_text(block)}"]
        lines += [
            f"- {label}: {getattr(block, attribute)}"
            for label, attribute in FIELDS.items()
            if getattr(block, attribute)
        ]
        parts.append("\n".join(lines))
    if session_log.closed:
        parts.append(f"{CLOSED_HEADING} ({session_log.closed_on})")
        parts.append("\n".join(f"- {line}" for line in session_log.closed))
    return "\n\n".join(parts) + "\n"


def session_text(block: Block) -> str:
    parts = [block.name] if block.name else []
    parts.append(block.kind)
    if block.session_id:
        parts.append(f"id {block.session_id}")
    parts.append(f"pane {block.pane}")
    return JOIN.join(parts)


def broken(number: int, what: str) -> Failed:
    return Failed(f"line {number}: {what}")


# The commands: each reads Herdr once, then changes the file under the lock.


def path() -> Path:
    """`$XDG_STATE_HOME/vox/log.md`, by default under `~/.local/state`: outside Vox's install
    folder, which every install replaces."""
    state = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(state) / "vox" / "log.md"


def old_path() -> Path:
    """The file before NEX-150, in Spanish: the first run that finds it and no `log.md` reads
    it, writes `log.md` and removes it."""
    return path().with_name("bitacora.md")


def show(now: datetime | None = None) -> str:
    """The session log checked against Herdr, written again if that changed it (see `check`)."""
    return change(None, now or datetime.now())


def set_session(
    session: str,
    *,
    task: str | None = None,
    progress: str | None = None,
    pending: str | None = None,
    now: datetime | None = None,
) -> None:
    """Create or update the block of `session`, a name or a pane id. An option left out keeps
    its value; an empty one removes its field. `Updated` changes with the task or the
    progress, which it dates, not with the pending item alone."""
    given = {
        attribute: one_line(attribute, value)
        for attribute, value in {"task": task, "progress": progress, "pending": pending}.items()
        if value is not None
    }
    if not given:
        raise Refused("give --task, --progress or --pending")
    when = now or datetime.now()

    def apply(session_log: SessionLog, agents: list[dict], tab: TabReader) -> None:
        agent = resolve(session, agents)
        block = block_of(session_log, agent)
        if block is None:
            block = Block(heading="", kind="", pane="")
            describe(block, agent, tab(agent))
            session_log.blocks.append(block)
        for attribute, value in given.items():
            setattr(block, attribute, value)
        if "task" in given or "progress" in given:
            block.updated = when.strftime("%Y-%m-%d %H:%M")

    change(apply, when)


def close_session(session: str, now: datetime | None = None) -> None:
    """Move the block of `session` to "Closed today": the owner said its work is finished."""
    when = now or datetime.now()

    def apply(session_log: SessionLog, agents: list[dict], tab: TabReader) -> None:
        block = block_of(session_log, resolve(session, agents))
        if block is not None:
            session_log.blocks.remove(block)
            close(session_log, block, OWNER_CLOSED, today(when))

    change(apply, when)


TabReader = Callable[[dict], dict | None]
Change = Callable[[SessionLog, list[dict], TabReader], None]


def change(apply: Change | None, now: datetime) -> str:
    """Under the lock: read Herdr and the file, check the file against Herdr, `apply` the
    command's change, and write it when the text changed, in one `os.replace`. Herdr is read
    under the lock: a list read before it could be older than what the other Vox wrote while
    this one waited. A missing file that would only get the empty session log is not created.

    With no `log.md`, a `bitacora.md` from before NEX-150 is read instead; once `log.md` is
    written, it goes, with its lock. With both, `log.md` wins and `bitacora.md` stays: only an
    older Vox could have written it after the move, and removing it could lose that."""
    file, old = path(), old_path()
    file.parent.mkdir(parents=True, exist_ok=True)
    tab = tab_reader()
    with locked(file.with_name("log.lock")):
        agents = read_agents()
        source = old if old.exists() and not file.exists() else file
        before = source.read_text(encoding="utf-8") if source.exists() else ""
        try:
            session_log = parse(before)
        except Failed as exc:
            raise Failed(f"{source.name} {exc}") from None
        check(session_log, agents, tab, today(now))
        if apply is not None:
            apply(session_log, agents, tab)
        after = render(session_log)
        if source == old or (after != before and (before or after != render(SessionLog()))):
            replace(file, after)
        if source == old:
            old.unlink()
            old.with_name("bitacora.lock").unlink(missing_ok=True)
    return after


def check(session_log: SessionLog, agents: list[dict], tab: TabReader, day: str) -> None:
    """Bring the session log in step with Herdr: "Closed today" of another day is emptied; a block
    whose session is gone moves there; the others get their heading and `Session` again."""
    if session_log.closed_on != day:
        session_log.closed, session_log.closed_on = [], ""
    kept = []
    for block, agent in zip(session_log.blocks, owners(session_log.blocks, agents), strict=True):
        if agent is None:
            close(session_log, block, SESSION_GONE, day)
        else:
            describe(block, agent, tab(agent))
            kept.append(block)
    session_log.blocks = kept


def owners(blocks: list[Block], agents: list[dict]) -> list[dict | None]:
    """The agent of each block, or None: first by session id, which follows a moved pane; then,
    for the blocks left, by pane and kind, which follow a Claude whose session id changed
    (`/clear`). An agent belongs to one block at most: a session resumed in the pane of a closed
    one keeps its own block. Never by name: Herdr clears it when the agent exits."""
    listed = [agent for agent in agents if agent.get("pane_id")]
    found: list[dict | None] = [None] * len(blocks)
    claimed: set[str] = set()

    def claim(index: int, fits: Callable[[dict], bool]) -> None:
        agent = next((a for a in listed if a["pane_id"] not in claimed and fits(a)), None)
        if agent is not None:
            found[index] = agent
            claimed.add(agent["pane_id"])

    for index, block in enumerate(blocks):
        if block.session_id:
            claim(index, lambda agent, block=block: session_id(agent) == block.session_id)
    for index, block in enumerate(blocks):
        if found[index] is None:
            claim(
                index,
                lambda agent, block=block: (
                    agent["pane_id"] == block.pane and agent.get("agent") == block.kind
                ),
            )
    return found


def block_of(session_log: SessionLog, agent: dict) -> Block | None:
    """After `check`, a block's pane is its agent's."""
    return next((block for block in session_log.blocks if block.pane == agent["pane_id"]), None)


def describe(block: Block, agent: dict, tab: dict | None) -> None:
    """Write what Herdr knows of the session: its heading, as a notice names it, and `Session`."""
    project = watch.project(agent)
    where = f"{watch.agent_name(agent)} in {project}" if project else watch.agent_name(agent)
    titled = watch.title(agent, tab)
    block.heading = f"{titled}{JOIN}{where}" if titled else where
    block.name = agent.get("name") or ""
    block.kind = agent.get("agent") or "agent"
    block.session_id = session_id(agent)
    block.pane = agent["pane_id"]


def close(session_log: SessionLog, block: Block, reason: str, day: str) -> None:
    summary = (block.progress or block.task).rstrip(".").rstrip()
    line = f"{block.heading}: {summary}. {reason}" if summary else f"{block.heading}: {reason}"
    # What waited on the owner outlives the session until the day ends (owner, 2026-12-15).
    session_log.closed.append(f"{line}{PENDING}{block.pending}" if block.pending else line)
    session_log.closed_on = day


def session_id(agent: dict) -> str:
    session = agent.get("agent_session")
    return str(session.get("value") or "") if isinstance(session, dict) else ""


def resolve(session: str, agents: list[dict]) -> dict:
    """The agent named `session`, or in pane `session`, as Vox's other commands take it."""
    for agent in agents:
        if agent.get("pane_id") and session in (agent.get("name"), agent["pane_id"]):
            if vox_own(agent, agents):
                raise Refused(f"{session} is Vox's own session")
            return agent
    raise Refused(f"no session {session} in herdr agent list")


def vox_own(agent: dict, agents: list[dict]) -> bool:
    """Vox's own agents, as the watcher leaves them out: `vox-codex` and its tab. Claude Desktop
    runs outside Herdr, with no HERDR_TAB_ID, and must still leave out the App Server in the tab
    of `vox-codex`."""
    own_tabs = {os.environ.get("HERDR_TAB_ID")}
    own_tabs |= {a.get("tab_id") for a in agents if a.get("name") == watch.CODEX_NAME}
    return any(watch.vox_own(agent, own_tab) for own_tab in own_tabs)


def one_line(attribute: str, value: str) -> str:
    text = " ".join(value.split())
    if len(text) > MAX_CHARS:
        raise Refused(
            f"{OPTIONS[attribute]} has {len(text)} characters, more than {MAX_CHARS}: shorten it"
        )
    return text


def today(now: datetime) -> str:
    return now.strftime("%Y-%m-%d")


def read_agents() -> list[dict]:
    try:
        return watch.agent_list()
    except HERDR_ERRORS as exc:
        raise Failed(f"cannot read herdr agent list: {exc}") from exc


def tab_reader() -> TabReader:
    """Each tab read once per command. `watch.tab_info` logs a failure on stdout, which carries
    the session log here."""
    tabs: dict[str, dict | None] = {}

    def tab(agent: dict) -> dict | None:
        tab_id = agent.get("tab_id")
        if not tab_id:
            return None
        if tab_id not in tabs:
            with contextlib.redirect_stdout(sys.stderr):
                tabs[tab_id] = watch.tab_info(tab_id)
        return tabs[tab_id]

    return tab


@contextlib.contextmanager
def locked(lock: Path) -> Iterator[None]:
    """Vox in Codex and in Claude Desktop may write at once: one waits for the other."""
    with lock.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def replace(file: Path, text: str) -> None:
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=file.parent, prefix=".log-", suffix=".tmp", delete=False
    ) as temporary:
        temporary.write(text)
    try:
        os.replace(temporary.name, file)
    except OSError:
        Path(temporary.name).unlink(missing_ok=True)
        raise
