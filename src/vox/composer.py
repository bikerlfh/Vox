"""`vox composer <session>`: what Claude's input box holds, so that Codex never types over the
owner's text (NEX-137).

Herdr reads a screen as text, and there Claude's own prompt suggestion and the owner's draft look
the same: only the style tells them apart, dim (SGR 2) for a suggestion. `classify` reads the
styled screen of `herdr agent read --format ansi`. Whatever it cannot tell is `unknown`, and Codex
then sends nothing.

From VoxRelay's `parse_composer` (`bridge/claude_input.py`), without its list of footer rows:
each new Claude Code footer stopped it. Below the box, a rule of shape decides instead.
"""

from __future__ import annotations

import itertools
import json
import re
import subprocess
from typing import NamedTuple

from vox.watch import error_text, herdr


class Composer(NamedTuple):
    state: str  # empty, suggestion, draft, dialog or unknown
    reason: str


class NotClaude(Exception):
    """The session is not a Claude Code session: only Claude's input box is known here."""


class HerdrFailed(Exception):
    """Herdr could not give the session, its pane or its screen."""


def check(session: str) -> Composer:
    """What `session`'s input box holds now, from Herdr: the agent, its pane, its screen, and the
    agent again, so that a session that changed meanwhile gives `unknown`."""
    before = _record("agent", session)
    if before.get("agent") != "claude":
        raise NotClaude(f"{session} is a {before.get('agent') or 'unknown'} session, not Claude")
    pane = _record("pane", before["pane_id"])
    screen = _run("agent", "read", before["pane_id"], "--source", "visible", "--format", "ansi")
    after = _record("agent", before["pane_id"])
    return settle(classify(screen), before, pane, after)


def settle(reading: Composer, before: dict, pane: dict, after: dict) -> Composer:
    """`reading`, the screen's state, checked against what Herdr knows of the session."""
    if any(before.get(key) != after.get(key) for key in WATCHED):
        return Composer("unknown", "the session changed while it was read")
    if (pane.get("scroll") or {}).get("offset_from_bottom", 0) != 0:
        return Composer("unknown", "the pane is scrolled up: its bottom is not on the screen")
    # Not the focus (NEX-149): Claude draws the box the same with it, and a key the owner types
    # turns the suggestion into a draft. Typing between this read and the send is the risk an
    # empty box already takes.
    if reading.state == "suggestion" and before.get("agent_status") not in ("idle", "done"):
        return Composer("unknown", "dim text on a session that is not idle")
    if reading.state == "dialog" and before.get("agent_status") != "blocked":
        return Composer("unknown", "a dialog on screen, but Herdr does not see the session blocked")
    return reading


WATCHED = ("agent_status", "focused", "state_change_seq")


def _run(*args: str) -> str:
    try:
        result = herdr(*args)
    except (OSError, subprocess.SubprocessError) as exc:  # no herdr, or a timeout
        raise HerdrFailed(f"herdr {args[0]} {args[1]}: {exc}") from exc
    if result.returncode != 0:
        raise HerdrFailed(f"herdr {args[0]} {args[1]}: {error_text(result)}")
    return result.stdout


def _record(kind: str, target: str) -> dict:
    """`herdr agent get` or `herdr pane get`: the agent's or the pane's record."""
    try:
        record = json.loads(_run(kind, "get", target))["result"][kind]
        if not isinstance(record, dict) or "pane_id" not in record:
            raise TypeError("no pane_id")
        return record
    except (ValueError, LookupError, TypeError) as exc:
        raise HerdrFailed(f"herdr {kind} get {target} gave no {kind}: {exc}") from exc


class _Char(NamedTuple):
    char: str
    dim: bool
    grey: bool
    inverse: bool


_ANSI = re.compile(r"\x1b\[([0-9;:?]*)([A-Za-z])|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b.")
_RULE = re.compile(r"^[─━═]{10,}$")
# Claude draws a session's title into the box's top border (VoxRelay NEX-120).
_TITLED_RULE = re.compile(r"^[─━═]{10,} [^\x00-\x1f\x7f]{1,200}? [─━═]+$")
_PROMPT = re.compile(r"^[\u276f>](?:\s|$)")
_DIALOG = re.compile(
    r"Do you want to|Would you like to|\u276f\s*\d+\.\s|\(y/n\)|Enter to confirm|Press Enter to",
    re.IGNORECASE,
)
_PLACEHOLDER = re.compile(r'^Try "[^"\n]{1,200}"$')
_CHIP = re.compile(r"^\[(?:Pasted text|Image) #\d")
# Below the box: Claude's footer (a status line, the mode row), a few rows that look like
# nothing else. A choice, a prompt, another box or another rule there is another screen.
MAX_ROWS_BELOW = 4
_NOT_FOOTER = re.compile(r"^(?:[\u276f\u203a>│┃╭╰]|\d{1,2}[.)]\s|[─-╿=_~-]{10,}$)")


def classify(screen: str) -> Composer:
    """The state of Claude's input box on a screen read with `--format ansi`.

    The box is the last pair of horizontal rules whose first inner row starts with the prompt
    mark, U+276F (the top rule may carry the session's title). Text after the mark: none is
    `empty`, Claude's placeholder `Try "…"` too; any character drawn without dim or grey is the
    owner's `draft`; all of it dim on one row is Claude's `suggestion`, unless it is a chip for
    pasted text or an image.
    """
    if "\x1b" not in screen:
        return Composer("unknown", "the screen has no styles, so a suggestion looks like a draft")
    lines = screen.split("\n")
    plain = ["".join(c.char for c in _chars(line)).strip() for line in lines]
    rules = [i for i, row in enumerate(plain) if _RULE.match(row) or _TITLED_RULE.match(row)]
    box = None
    for top, bottom in itertools.pairwise(rules):
        if bottom - top >= 2 and _RULE.match(plain[bottom]) and _PROMPT.match(plain[top + 1]):
            box = (top, bottom)
    # Below the box, or the last rows without one: never the box's own rows, a draft.
    if any(_DIALOG.search(row) for row in plain[box[1] if box else -20 :]):
        return Composer("dialog", "a dialog or a list of choices")
    if box is None:
        return Composer("unknown", "no input box on the screen")
    top, bottom = box
    below = [row for row in plain[bottom + 1 :] if row]
    if len(below) > MAX_ROWS_BELOW or any(_NOT_FOOTER.match(row) for row in below):
        return Composer("unknown", "something other than Claude's footer is below the input box")
    return _input(_after_marker([_chars(line) for line in lines[top + 1 : bottom]]))


def _input(rows: list[list[_Char]]) -> Composer:
    if any(c.inverse for row in rows for c in row):
        return Composer("unknown", "a cursor is drawn in the input box")
    visible = [[c for c in row if not c.char.isspace() and c.char not in "│┃"] for row in rows]
    chars = [c for row in visible for c in row]
    if not chars:
        return Composer("empty", "nothing after \u276f")
    if any(not (c.dim or c.grey) for c in chars):
        return Composer("draft", "text typed in the input box")
    text = "".join(c.char for row in rows for c in row).strip()
    if _CHIP.match(text):
        return Composer("draft", "pasted text or an image in the input box")
    if sum(1 for row in visible if row) > 1:
        return Composer("unknown", "faint text on several rows")
    if _PLACEHOLDER.match(text):
        return Composer("empty", 'Claude\'s placeholder Try "…"')
    if all(c.dim for c in chars):
        return Composer("suggestion", "Claude's own suggestion, drawn dim")
    return Composer("unknown", "grey text that is not Claude's placeholder")


def _after_marker(rows: list[list[_Char]]) -> list[list[_Char]]:
    """The box's rows without the border, the spaces and the prompt mark before the text."""
    first = rows[0]
    start = 0
    while start < len(first) and first[start].char in " \xa0│┃":
        start += 1
    if start < len(first) and first[start].char in "\u276f>":
        start += 1
    return [first[start:], *rows[1:]]


def _chars(line: str) -> list[_Char]:
    """The visible characters of an ANSI line, each with the style it is drawn in."""
    pen = _Pen()
    out: list[_Char] = []
    pos = 0
    for match in _ANSI.finditer(line):
        out += [pen.draw(c) for c in line[pos : match.start()]]
        pos = match.end()
        if match.group(2) == "m":
            pen.apply(match.group(1) or "")
    return out + [pen.draw(c) for c in line[pos:]]


class _Pen:
    """The SGR state that matters here: dim, a grey foreground, inverse video."""

    def __init__(self) -> None:
        self.dim = self.grey = self.inverse = False

    def draw(self, char: str) -> _Char:
        return _Char(char, self.dim, self.grey, self.inverse)

    def apply(self, params: str) -> None:
        # `;` separates codes; `:` separates a code's own sub-parameters (`4:2`, `38:5:8`).
        fields = params.split(";") if params else ["0"]
        index = 0
        while index < len(fields):
            parts = fields[index].split(":")
            index += 1
            code = int(parts[0]) if parts[0].isdigit() else (0 if not parts[0] else -1)
            if code in (38, 48, 58):  # a foreground, background or underline colour
                if len(parts) > 1:
                    color = parts[1:]
                else:
                    width = {"5": 2, "2": 4}.get(fields[index] if index < len(fields) else "", 0)
                    color = fields[index : index + width]
                    index = index + width if width else len(fields)  # malformed: ignore the rest
                if code == 38:
                    self.grey = _grey(color)
            elif code == 0:
                self.dim = self.grey = self.inverse = False
            elif code in (2, 22):
                self.dim = code == 2
            elif code in (7, 27):
                self.inverse = code == 7
            elif code == 90:
                self.grey = True
            elif 30 <= code <= 37 or code == 39 or 91 <= code <= 97:
                self.grey = False


def _grey(color: list[str]) -> bool:
    """Whether a 256-colour (`5;n`) or truecolor (`2;r;g;b`, or `2::r:g:b`) foreground is grey."""
    if color[:1] == ["5"] and len(color) >= 2:
        number = int(color[1]) if color[1].isdigit() else -1
        return number == 8 or 232 <= number <= 255  # bright black, the grey ramp
    if color[:1] == ["2"] and len(color) >= 4:
        rgb = [int(v) if v.isdigit() else -1 for v in color[-3:]]
        return min(rgb) >= 0 and max(rgb) - min(rgb) <= 16  # r = g = b, within a tolerance
    return False
