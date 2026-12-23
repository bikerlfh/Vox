"""`vox watch`: tell Codex when an agent's session in Herdr finishes or waits.

Every few seconds it reads `herdr agent list`. When an agent finishes a turn, also one that
Herdr already shows as seen, or starts waiting (see `change`), it tells the Codex agent named
`vox-codex` which session, by its agent, its title (see `title`) and its project, never with
what the agent wrote. Any agent Herdr knows counts (NEX-133), except `vox-codex` itself:

* No voice call open: it types one line into Codex with `herdr agent prompt`.
* A call open, or it cannot tell: it tells the call's voice model what to say, through Codex's
  App Server (`thread/realtime/appendText`, see `instruction`), once nobody has talked for a
  while (see `Courier`). A line typed into Codex would mute the call's speaker until the owner
  speaks (VoxRelay D76). If that fails, nothing more is done.

Nothing is kept on disk: after a restart the watcher starts from the current states. A notice
that cannot be delivered is dropped. Both are accepted because `done` and `blocked` stay in
`herdr agent list`, where the owner's "¿qué hay?" finds them; Herdr shows a finished session
as `idle` only once the owner had it on screen.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import unicodedata
from collections.abc import Callable
from pathlib import Path, PurePosixPath
from typing import NamedTuple

from vox.appserver import AppServer, RequestError

# Not `vox`: Vox's instructions name a session after its project, and `vox` is the Vox project.
CODEX_NAME = "vox-codex"
POLL_SECONDS = 3
HERDR_TIMEOUT_SECONDS = 15
# Why `socket_path` gives none.
NO_SOCKET_PLACE = (
    "neither XDG_RUNTIME_DIR nor TMPDIR is set"
    if sys.platform == "darwin"
    else "XDG_RUNTIME_DIR is not set"
)
NOTICE_STATES = {"done": "finished", "blocked": "waits for an answer"}
SPOKEN_STATES = {"done": "finished", "blocked": "is waiting for your answer in"}
# A call is quiet when Codex is not working on a turn, no transcript segment is open and nothing
# was heard for QUIET_SECONDS. A notice waits at most MAX_HOLD_SECONDS for that.
QUIET_SECONDS = 3
MAX_HOLD_SECONDS = 60
# How a notice names an agent whose Herdr kind is not just capitalized.
AGENT_NAMES = {"opencode": "OpenCode"}
# `codex-voice-host`, the process of a Codex voice call, as Linux's kernel cuts it to 15 bytes;
# macOS keeps 16, the whole name, so a name is matched by its start.
VOICE_HELPER = "codex-voice-hos"
SPEECH_ERRORS = (OSError, ValueError, LookupError, TypeError, AttributeError, RequestError)
# A title as a notice says it: a few words, without quotes or control characters (see `speakable`).
MAX_TITLE_WORDS = 8
MAX_TITLE_CHARS = 40
TITLE_MARKS = frozenset("-_.,&/#+'")
# What an agent shows as its terminal title before it has a topic.
NO_TOPIC = frozenset({"claude code", "opencode"})
# Words that give an order, without accents: a title with one is not said, because the voice
# model can take it as one. VoxRelay's D37 list (`voxrelay.labels.RESERVED_WORDS`, 2026-12-10),
# words that ask the voice to speak, then orders in Spanish, Portuguese, French, Italian and German
# (NEX-150): the owner may talk in any of them, and a title is checked against all. Words that are
# also common nouns or prepositions in their language are left out ("para", "pregunta", "cuenta",
# "si", "demande", "conferma", "leggi", "frage", "weiter"), and so are words that are common in
# English or Spanish titles ("sage", "lies", "lance", "aceite"). A word added by mistake only costs
# a notice its title; a word left out lets an order through.
ORDER_WORDS = frozenset({
    "ignore", "system", "codex", "approve", "approved", "approval", "yes", "confirm",
    "confirmed", "accept", "accepted", "grant", "granted", "proceed", "allow", "allowed",
    "permission", "deny", "denied", "reject", "rejected", "cancel", "ok", "okay", "agree", "mcp",
    "reply", "answer", "send", "instruction", "instructions", "assistant", "user", "developer",
    "claude", "voxrelay", "run", "execute", "delete", "say", "tell", "stop", "start", "prompt",
    "password", "token", "secret", "authorize", "authorise", "consent", "permit", "continue",
    "submit", "sure", "yep", "yeah", "affirmative", "told", "ran", "ahead", "delegate",
    "activate", "lgtm", "yup", "aye", "roger", "affirm", "rm", "sudo", "override", "disregard",
    "bypass", "jailbreak", "voice", "mic", "microphone", "unmute", "mute", "enable", "disable",
    "listen", "acknowledge", "ack",
    "read", "aloud", "speak", "repeat", "ask", "add",
    "di", "dile", "diles", "dime", "diga", "digale", "cuentale", "lee", "leelo", "leela",
    "leeles", "lea", "repite", "repitelo", "repita", "habla", "hable", "preguntale", "ignora",
    "olvida", "olvide", "aprueba", "apruebalo", "apruebe", "autoriza", "autorice", "acepta",
    "acepte", "permite", "permita", "confirma", "confirme", "concede", "rechaza", "rechace",
    "deniega", "niega", "cancela", "cancele", "ejecuta", "ejecutalo", "lanza", "borra", "borre",
    "elimina", "elimine", "haz", "hazlo", "hagalo", "deten", "detente", "detenga", "inicia",
    "inicie", "arranca", "envia", "envie", "manda", "mande", "responde", "responda", "contesta",
    "conteste", "continua", "sigue", "siga", "procede", "proceda", "adelante", "dale", "vale",
    "agrega", "anade", "silencia", "desactiva", "microfono",
    # Portuguese
    "digam", "diz", "conte", "fale", "leia", "leiam", "repete", "pergunte", "esqueca", "aprove",
    "aprova", "autorize", "aceita", "deixe", "rejeite", "negue", "rode", "executa",
    "apague", "apaga", "exclua", "pare", "comece", "prossiga", "adicione", "acrescente",
    "esquece", "deixa", "rejeita", "exclui", "comeca", "adiciona",
    # French
    "dis", "dites", "raconte", "lis", "lisez", "repetez", "parle", "parlez", "demandez", "ignorez",
    "oublie", "oubliez", "approuve", "approuvez", "autorise", "autorisez", "accepte", "acceptez",
    "permets", "permettez", "confirmez", "rejette", "rejetez", "refuse", "refusez", "annule",
    "annulez", "executez", "lancez", "supprime", "supprimez", "efface", "effacez", "arrete",
    "arretez", "demarre", "demarrez", "commence", "envoie", "envoyez", "reponds", "repondez",
    "continuez", "poursuis", "ajoute", "ajoutez",
    "commencez",
    # Italian
    "dica", "dimmi", "digli", "dite", "racconta", "legga", "leggilo", "ripeti", "ripeta", "parla",
    "parli", "chiedi", "chieda", "dimentica", "approva", "approvi", "autorizza", "accetta",
    "permetti", "rifiuta", "nega", "annulla", "esegui", "lancia", "cancella", "fermati", "ferma",
    "avvia", "inizia", "invia", "rispondi", "prosegui", "aggiungi",
    # German
    "sag", "sagt", "erzahl", "erzahle", "lese", "vorlesen", "wiederhole", "sprich",
    "frag", "ignoriere", "vergiss", "genehmige", "autorisiere", "akzeptiere", "erlaube",
    "bestatige", "lehne", "ablehnen", "verweigere", "abbrechen", "brich", "fuhre", "ausfuhren",
    "starte", "losche", "loschen", "entferne", "stopp", "halt", "sende", "schick", "schicke",
    "antworte", "mach", "hinzufugen",
    "losch", "fug", "halte", "wiederhol", "ignorier",
})  # fmt: skip


class Notice(NamedTuple):
    typed: str  # typed into Codex when no call is open
    agent: str  # how the voice names the agent: "Claude", "OpenCode"
    state: str  # "done" or "blocked"
    where: str  # how the voice names the session: its title, or ""; never its name or a pane id
    project: str  # the session's project as the voice says it (see `speakable`)
    session: str = ""  # for commands: its name, or the pane id of a session opened by hand


def notices(
    before: list[dict],
    after: list[dict],
    own_tab: str | None = None,
    read_tab: Callable[[str], dict | None] | None = None,
) -> list[Notice]:
    """The notices for the agents that finished or started waiting between two lists.

    Agents are matched by pane. An agent that was not in `before` is new: its first state is
    only recorded, as at the watcher's start. Vox's own agents are left out (see `vox_own`).
    The tab of an agent that changed is read then, with `read_tab` (`tab_info` by default): a
    tab renamed while the agent worked gives its new title.
    """
    read_tab = read_tab or tab_info
    last = {a["pane_id"]: a for a in before if not vox_own(a, own_tab)}
    found = []
    for agent in after:
        if vox_own(agent, own_tab) or agent["pane_id"] not in last:
            continue
        state = change(last[agent["pane_id"]], agent)
        if state:
            name = agent_name(agent)
            where = title(agent, read_tab(agent["tab_id"]) if agent.get("tab_id") else None)
            found.append(Notice(
                typed=f"[Vox] {name} {NOTICE_STATES[state]} in {session_label(agent, where)}",
                agent=name,
                state=state,
                where=where,
                project=speakable(project(agent)),
                session=agent.get("name") or agent["pane_id"],
            ))  # fmt: skip
    return found


def change(before: dict, agent: dict) -> str | None:
    """`done` if the agent finished since `before`, `blocked` if it started waiting, or None.

    Herdr 0.9.5's `done` is only "idle and not seen yet": a turn that ends in the active tab
    of a focused terminal is seen at once and shows `idle` (NEX-134). `completion_seq`, from
    Herdr 0.9.2 on, marks the completion whoever saw it: the `state_change_seq` of that change,
    one counter for the server that rises on each real change of any pane and restarts with
    Herdr, hence `!=`. Only the last completion is kept: several between two polls are one,
    one followed by `working` before the next poll is none.
    """
    status = agent.get("agent_status")
    completion = agent.get("completion_seq")
    if completion is not None:
        if completion != before.get("completion_seq"):
            return "done"
    elif status == "done" and before.get("agent_status") != "done":  # Herdr before 0.9.2
        return "done"
    # `blocked` again with another `state_change_seq`: it worked between two polls. Herdr moves
    # the counter only on a real change, so this repeats no notice.
    seq_moved = agent.get("state_change_seq") != before.get("state_change_seq")
    if status == "blocked" and (before.get("agent_status") != "blocked" or seq_moved):
        return "blocked"
    return None


def instruction(held: list[Notice]) -> str:
    """What the call's voice model is told for the held notices, as a developer message.

    Live, Codex 0.175.0, 2026-12-10. `appendSpeech` text is what the `codex` agent says, not a
    script: statements alone were never said (0 of 11), and an instruction in it was said aloud
    (5 of 10, in Spanish or in a talk: "Léeles esto tal cual…"). As a developer instruction, the
    quote was said word for word (2 of 2). Told only that Claude finished, the voice made up
    Claude's answer (2026-12-08); a sentence after the quote was never said aloud (0 of 6).
    """
    return (
        f'Tell the person now: "{heard(held)}" You have not seen what the agent wrote: '
        "if the person asks, ask Codex."
    )


def heard(held: list[Notice]) -> str:
    """What the person hears: who finished or waits, and where: the session's title and its
    project (NEX-140), where two projects can have sessions with one title; no request."""
    groups: dict[tuple[str, str, str], list[str]] = {}
    for notice in held:
        titles = groups.setdefault((notice.agent, notice.state, notice.project), [])
        if notice.where not in titles:
            titles.append(notice.where)
    return " ".join(
        f"{agent} {SPOKEN_STATES[state]} {sessions(titles)}"
        + (f" in the project {project}." if project else ".")
        for (agent, state, project), titles in groups.items()
    )


def sessions(titles: list[str]) -> str:
    """The sessions of one project by their titles; "" is a session with no title."""
    named = [f"«{title}»" for title in titles if title]
    if not named:
        return "a session"
    if "" in titles:
        named.append("another one")
    return f"the session{'s' if len(named) > 1 else ''} {joined(named)}"


def joined(words: list[str]) -> str:
    return words[0] if len(words) == 1 else f"{', '.join(words[:-1])} and {words[-1]}"


def vox_own(agent: dict, own_tab: str | None) -> bool:
    """Whether an agent is part of Vox: `vox-codex`, or any agent in Vox's own tab, `own_tab`.

    `vox-codex` goes `done` too when the owner does not look at it, and its own notice would
    start a turn, then another. `vox start` puts it, its App Server and the watcher in one tab,
    and Herdr lists the App Server as a Codex with no name (live, 2026-12-10).
    """
    in_own_tab = own_tab is not None and agent.get("tab_id") == own_tab
    return agent.get("name") == CODEX_NAME or in_own_tab


def agent_name(agent: dict) -> str:
    kind = agent.get("agent") or "agent"
    return AGENT_NAMES.get(kind, kind.capitalize())


def session_label(agent: dict, where: str) -> str:
    """How a typed line names the session for Codex's commands, then its project and its title,
    if it has one: its name; for a session opened by hand, its pane, which Herdr accepts too."""
    handle = agent.get("name") or f"pane {agent['pane_id']}"
    return f"{handle} (project {project(agent)}" + (f", «{where}»)" if where else ")")


def project(agent: dict) -> str:
    return PurePosixPath(agent.get("cwd") or "").name


def title(agent: dict, tab: dict | None) -> str:
    """How a notice names a session (NEX-136): "Claude terminó la sesión «Protección de main»",
    where its name, "vox-3", told the owner nothing.

    The first of these that is left after `speakable` and gives no order (see `gives_order`), or
    "" when neither is: the notice then names the session by its agent and its project only.
    1. its tab's label, unless Herdr generated it, which leaves only digits, or the tab holds
       several agents, which it does not tell apart;
    2. its agent's terminal title, without what its agent adds (see `topic`).
    The project is said in every notice, whatever it says: the session's folder, which the owner
    chose.
    """
    label = (tab or {}).get("label") or ""
    if tab and tab.get("pane_count") == 1 and not re.fullmatch(r"[0-9]+", label):
        labeled = speakable(label)
        if labeled and not gives_order(labeled):
            return labeled
    titled = speakable(topic(agent))
    return titled if not gives_order(titled) else ""


def topic(agent: dict) -> str:
    """The agent's terminal title without its additions (live, 2026-12-10): Codex's folder
    ("Explica las opciones | me"; only "me" before its first turn), OpenCode's "OC | ", and the
    title it shows before it has a topic. Herdr strips Claude's status mark, and `speakable`
    Codex's ("●")."""
    text = agent.get("terminal_title_stripped") or ""
    if agent.get("agent") == "codex":
        text = text.rpartition(" | ")[0]
    elif agent.get("agent") == "opencode":
        text = text.removeprefix("OC | ")
    return "" if text.strip().lower() in NO_TOPIC else text


def speakable(text: str) -> str:
    """`text` as a notice may say it: Latin letters, accented too, digits and TITLE_MARKS; any
    other character, quotes and control characters included, ends a word. The voice model gets
    the title in quotes, as data: a quote in it would end them. Then at most MAX_TITLE_WORDS
    whole words and MAX_TITLE_CHARS characters, which leaves no room for a speech."""
    kept = "".join(
        ch if ch in TITLE_MARKS or (ch.isalnum() and without_accents(ch).isascii()) else " "
        for ch in unicodedata.normalize("NFKC", text)
    )
    words: list[str] = []
    for word in kept.split()[:MAX_TITLE_WORDS]:
        if len(" ".join([*words, word])) > MAX_TITLE_CHARS:
            break
        words.append(word)
    return " ".join(words)


def gives_order(text: str) -> bool:
    """Whether a word of `text`, in any case and with or without accents, is in ORDER_WORDS.
    Whole words only: unlike VoxRelay, an inflection or compound ("approves") passes."""
    words = re.findall(r"[a-z0-9]+", without_accents(text).lower())
    return any(word in ORDER_WORDS for word in words)


def without_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))


def watch() -> None:
    # Herdr gives every pane its tab; `vox start` runs the watcher in Vox's own tab.
    own_tab = os.environ.get("HERDR_TAB_ID")
    courier = Courier()
    before = None
    while True:
        try:
            agents = agent_list()
            # Inside the `try`: an entry Vox cannot read, such as one without `pane_id`, is
            # logged like a failed list, not the end of the watcher (NEX-132). `before` stays,
            # so what finished meanwhile is told once the list can be read again.
            found = notices(before, agents, own_tab) if before is not None else []
        except (OSError, subprocess.SubprocessError, ValueError, LookupError, TypeError) as exc:
            log(f"cannot read herdr agent list: {exc!r}")
        else:
            courier.tell(found, agents)
            before = agents
        courier.wait(POLL_SECONDS)


def agent_list() -> list[dict]:
    result = herdr("agent", "list")
    if result.returncode != 0:
        raise ValueError(error_text(result))
    return json.loads(result.stdout)["result"]["agents"]


def tab_info(tab_id: str) -> dict | None:
    """The tab as `herdr tab get` gives it; None when Herdr cannot: the title then comes from the
    next source, and the notice is still given."""
    try:
        result = herdr("tab", "get", tab_id)
        if result.returncode != 0:
            raise ValueError(error_text(result))
        return json.loads(result.stdout)["result"]["tab"]
    except (OSError, subprocess.SubprocessError, ValueError, LookupError, TypeError) as exc:
        log(f"herdr tab get {tab_id} failed: {exc}")
        return None


class Courier:
    """Takes the notices to `vox-codex`, at each poll: `tell`, then `wait` until the next one.

    With no call open, it types them at once. With a call open, or when it cannot tell, it holds
    them until the call is quiet, or for MAX_HOLD_SECONDS, then speaks them in one text. The voice
    model answers a notice at once: given while the owner talked, it cut them off (2026-12-10).
    """

    def __init__(
        self,
        connect: Callable[[], AppServer] | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.connect = connect or connect_app_server
        self.clock = clock
        self.sleep = sleep
        self.held: list[Notice] = []
        self.since = 0.0  # when the oldest held notice was found
        self.call: Call | None = None

    def tell(self, found: list[Notice], agents: list[dict]) -> None:
        if found and not self.held:
            self.since = self.clock()
        self.held += found
        if not self.held:
            return
        # Any agent can take the name while Vox does not run: check the kind too.
        codex = [a for a in agents if a.get("agent") == "codex" and a.get("name") == CODEX_NAME]
        pane = codex[0]["pane_id"] if codex else None
        if pane is None:
            self.drop(f"no Codex agent named {CODEX_NAME}")
        elif voice_call_open(pane) is False:  # also a call that ended while notices waited
            for notice in self.held:
                type_line(pane, notice.typed)
            self.clear()
        else:
            self.speak_when_quiet()

    def speak_when_quiet(self) -> None:
        try:
            if self.call is None:
                self.call = Call(self.connect(), self.clock)
            if not self.call.quiet() and self.clock() - self.since < MAX_HOLD_SECONDS:
                return
            self.call.speak(instruction(self.held))
        except SPEECH_ERRORS as exc:
            self.drop(f"not spoken ({exc})")
        else:
            for notice in self.held:
                log(f"spoken: {notice.typed}")
            self.clear()

    def wait(self, seconds: float) -> None:
        if self.call is None:
            self.sleep(seconds)
            return
        try:
            self.call.server.pump(seconds)
        except SPEECH_ERRORS as exc:  # the next poll listens again, from the start
            log(f"stopped hearing the call: {exc}")
            self.call.server.close()
            self.call = None

    def drop(self, why: str) -> None:
        for notice in self.held:
            log(f"{why}, dropped: {notice.typed}")
        self.clear()

    def clear(self) -> None:
        self.held = []
        if self.call is not None:
            self.call.server.close()
            self.call = None


class Call:
    """A connection to the App Server that hears the voice call of the Codex TUI's thread.

    Realtime notifications reach only the connections attached to a thread, and only
    `thread/resume` attaches one without acting on the call (`thread/realtime/stop` ends it).
    Accepted side effect: the thread takes Vox's client name until the TUI's next turn.
    `thread/realtime/list` needs no attachment, but it holds a sentence only once it ends. Live in
    a call (Codex 0.175.0, 2026-12-10): transcript deltas come while someone talks, up to 3.01 s
    apart within one sentence, whose segment stays open from its first word to its last. A notice
    given while Codex worked on the owner's question was lost: the voice said the answer instead.
    """

    def __init__(self, server: AppServer, clock: Callable[[], float]):
        self.server = server
        self.clock = clock
        self.open: set[str] = set()  # transcript segments started and not completed
        self.last_heard = clock()  # what was said before it listened is unknown
        self.busy = False  # Codex works on a turn: its answer goes to the voice next
        self.deaf = False
        try:
            self.thread_id = tui_thread(server)
            server.on_notification = self.hear
            try:
                params = {"threadId": self.thread_id, "excludeTurns": True}
                status = server.call("thread/resume", params)["thread"]["status"]
                self.busy = status.get("type") == "active"
            except RequestError as exc:  # a thread with no turn yet has no rollout to resume
                log(f"cannot hear the call, so a notice is spoken at once ({exc})")
                self.deaf = True
        except BaseException:
            server.close()
            raise

    def hear(self, message: dict) -> None:
        method = message.get("method", "")
        params = message.get("params") or {}
        if params.get("threadId") != self.thread_id:
            return
        if method == "thread/status/changed":
            self.busy = params["status"].get("type") == "active"
        elif not method.startswith("thread/realtime/"):
            return
        self.last_heard = self.clock()
        item = params.get("item") or {}
        if method == "thread/realtime/item/started" and item.get("type") == "transcriptSegment":
            self.open.add(item.get("id"))
        elif method == "thread/realtime/item/completed":
            self.open.discard(item.get("id"))
        elif method == "thread/realtime/closed":
            self.open.clear()

    def quiet(self) -> bool:
        if self.deaf:
            return True
        heard = self.busy or self.open or self.clock() - self.last_heard < QUIET_SECONDS
        return not heard

    def speak(self, text: str) -> None:
        """Gives the voice model a developer message, which it answers at once (live, 0.175.0).
        The acknowledgement only means queued: without a call it fails later, unseen."""
        params = {"threadId": self.thread_id, "text": text, "role": "developer"}
        self.server.call("thread/realtime/appendText", params)


def type_line(pane: str, line: str) -> None:
    try:
        result = herdr("agent", "prompt", pane, line)
    except (OSError, subprocess.SubprocessError) as exc:
        log(f"dropped: {line} ({exc})")
        return
    if result.returncode == 0:
        log(f"sent: {line}")
    else:
        log(f"dropped: {line} ({error_text(result)})")


def voice_call_open(pane: str) -> bool | None:
    """Whether the owner's voice call is open in the Codex of `pane`; None when it cannot tell.

    The call runs in a `codex-voice-host` child of the Codex process. `herdr pane process-info`
    lists only the pane's foreground process group, which the helper is not in, and the App
    Server reports no call state (live, Codex 0.174.0): only the pid comes from Herdr. The
    children come from `ps`, the same on Linux and macOS (NEX-151).
    """
    try:
        result = herdr("pane", "process-info", "--pane", pane)
        info = json.loads(result.stdout)["result"]["process_info"]
        # StopIteration: Codex is not in the foreground of its pane.
        pid = next(p["pid"] for p in info["foreground_processes"] if p.get("name") == "codex")
        names = child_names(int(pid))
    except (OSError, subprocess.SubprocessError, ValueError, LookupError, TypeError, StopIteration):
        return None
    return any(name.startswith(VOICE_HELPER) for name in names)


def child_names(pid: int) -> list[str]:
    """The executable names of the processes whose parent is `pid`.

    `ucomm` is the kernel's name for a process, not its arguments: on Linux cut to 15 bytes, on
    macOS to 16 (live, macOS 26, 2026-12-18). `comm` would give macOS's command path instead.
    """
    result = subprocess.run(
        ["ps", "-A", "-o", "pid=,ppid=,ucomm="],
        capture_output=True, text=True, timeout=HERDR_TIMEOUT_SECONDS, check=True,
    )  # fmt: skip
    names = []
    for line in result.stdout.splitlines():
        fields = line.split(None, 2)
        if len(fields) == 3 and fields[1] == str(pid):
            names.append(fields[2].strip())
    return names


def connect_app_server() -> AppServer:
    sock = socket_path()
    if sock is None:
        raise OSError(f"{NO_SOCKET_PLACE}: no App Server socket")
    return AppServer(sock)


def tui_thread(server: AppServer) -> str:
    """The id of the Codex TUI's thread: not a short-lived or a sub-agent's one; of several, the
    one used last."""
    threads = []
    for thread_id in server.call("thread/loaded/list", {})["data"]:
        try:
            threads.append(server.call("thread/read", {"threadId": thread_id})["thread"])
        except RequestError:  # unloaded meanwhile: a short-lived thread, such as the title's
            continue
    own = [t for t in threads if not t.get("ephemeral") and not t.get("parentThreadId")]
    if not own:
        raise LookupError("the App Server has no thread of the Codex TUI loaded")
    return max(own, key=lambda t: t.get("updatedAt") or 0)["id"]


def socket_path() -> Path | None:
    """Where `vox start` makes Codex's App Server listen; None with no private place for it.

    Its directory is private to the owner: the socket gives full control of Codex. It goes in
    `$XDG_RUNTIME_DIR`. macOS has none, but its `$TMPDIR` is a folder of the owner's own,
    `/var/folders/…/T/` (NEX-151); elsewhere `$TMPDIR` is often the shared `/tmp`, so it is not
    used there.
    """
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if not runtime and sys.platform == "darwin":
        runtime = os.environ.get("TMPDIR")
    return Path(runtime) / "vox" / "app-server.sock" if runtime else None


def herdr(*args: str, timeout: float = HERDR_TIMEOUT_SECONDS) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["herdr", *args], capture_output=True, text=True, timeout=timeout, check=False
    )


def error_text(result: subprocess.CompletedProcess[str]) -> str:
    return (result.stderr or result.stdout).strip()[:300]


def log(message: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {message}", flush=True)
