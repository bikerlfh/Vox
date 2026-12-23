"""How `vox composer` tells Claude's input box apart: empty, Claude's suggestion, the owner's
draft, a dialog, or something it cannot tell (NEX-137).

Every file in `screens/` is real output of `herdr agent read <pane> --source visible --format
ansi` (Herdr 0.9.5, Claude Code 2.1.346, 2026-12-14), from a throwaway Claude session in a
scratch folder:

- `startup-trust-dialog`: the folder trust question at startup (`blocked`).
- `new-session-try`: a new session with its placeholder `Try "fix lint errors"`, drawn dim.
- `after-turn-1`, `idle-after-long-turn`, `done-empty`: an empty box after a turn.
- `suggestion`: Claude's prompt suggestion after a turn, `Añade también multiplica(a, b)`, dim.
- `done-draft`: text typed with `herdr pane send-text` after a turn.
- `working-empty`, `working-draft`: while Claude works (grey prompt mark), empty and typed in.
- `slash-completion`, `slash-start`: `revisa /com` and `/com` typed, with the command menu.
- `pasted-text`: five lines typed at once.
- `idle-manual-mode`: an empty box in manual mode (another footer).
- `permission-dialog`: a permission request (`blocked`).
- `rewind-menu`: the Rewind menu, opened by a double Esc on an empty box.
- `suggestion-focused`: a suggestion, `Añade también una función multiplica(a, b)`, with the pane
  focused and the owner at the terminal (Claude Code 2.1.347, 2026-12-15, NEX-149). Forty reads,
  one a second, gave this same screen: no cursor and no other style than without the focus.

`AGENT` and `PANE` are the fields `settle` reads from a real `herdr agent get` and `herdr pane
get` of that session.

The synthetic variants change only the input row (or the rows around the box) of the real
`suggestion` screen, to the cases of NEX-137's table that were not captured.
"""

import re
from pathlib import Path

import pytest

from vox.composer import Composer, classify, settle

SCREENS = Path(__file__).parent / "screens"
REAL = (SCREENS / "suggestion.ansi").read_text()
INPUT_ROW = "\u276f\xa0\x1b[0m\x1b[2mAñade también multiplica(a, b)\x1b[0m"


def screen(name: str) -> str:
    return (SCREENS / f"{name}.ansi").read_text()


def with_input(row: str) -> str:
    """The real suggestion screen with another input row."""
    assert INPUT_ROW in REAL
    return REAL.replace(INPUT_ROW, row)


@pytest.mark.parametrize(
    ("name", "state"),
    [
        ("startup-trust-dialog", "dialog"),
        ("new-session-try", "empty"),
        ("after-turn-1", "empty"),
        ("idle-after-long-turn", "empty"),
        ("done-empty", "empty"),
        ("suggestion", "suggestion"),
        ("done-draft", "draft"),
        ("working-empty", "empty"),
        ("working-draft", "draft"),
        ("slash-completion", "draft"),
        ("slash-start", "draft"),
        ("pasted-text", "draft"),
        ("idle-manual-mode", "empty"),
        ("permission-dialog", "dialog"),
        ("rewind-menu", "unknown"),
        ("suggestion-focused", "suggestion"),
    ],
)
def test_real_screens(name: str, state: str) -> None:
    assert classify(screen(name)).state == state


@pytest.mark.parametrize(
    ("row", "state"),
    [
        # Typed text has no style; one plain character makes the whole box a draft.
        ("\u276f\xa0y además revisa el webhook de", "draft"),
        ("\u276f\xa0revisa /com\x1b[2mmit +2\x1b[0m", "draft"),
        ("\u276f\xa0\x1b[2mborra\x1b[22m la rama", "draft"),
        ('\u276f\xa0Try "algo"', "draft"),
        # Dim alone is a suggestion, however the dim is set.
        ("\u276f\xa0\x1b[0;2mcorre los tests\x1b[0m", "suggestion"),
        ("\u276f\xa0\x1b[2;38;5;8mcorre los tests\x1b[0m", "suggestion"),
        # Dim that is not a suggestion: a paste or an image Claude shows as a chip.
        ("\u276f\xa0\x1b[2m[Pasted text #1 +20 lines]\x1b[0m", "draft"),
        ("\u276f\xa0\x1b[2m[Image #1]\x1b[0m", "draft"),
        # Cannot tell: a visible cursor, grey that is not the placeholder.
        ("\u276f\xa0\x1b[7m \x1b[27m\x1b[2mcorre los tests\x1b[0m", "unknown"),
        ("\u276f\xa0\x1b[38;5;8mcorre los tests\x1b[0m", "unknown"),
        # Underline styles carry sub-parameters and colours that are not dim (final review).
        ("\u276f\xa0\x1b[4:2mrevisa el webhook\x1b[0m", "draft"),
        ("\u276f\xa0\x1b[58;5;2mrevisa el webhook\x1b[0m", "draft"),
        ("\u276f\xa0\x1b[58:5:2mrevisa el webhook\x1b[0m", "draft"),
        ("\u276f\xa0\x1b[2;4:0mcorre los tests\x1b[0m", "suggestion"),
        # A draft that reads like a dialog is still a draft.
        ("\u276f\xa01. arregla el test de pagos", "draft"),
        ("\u276f\xa0Do you want to add tests too?", "draft"),
    ],
)
def test_synthetic_input_rows(row: str, state: str) -> None:
    assert classify(with_input(row)).state == state


def test_dim_text_on_two_rows_is_unknown() -> None:
    two_rows = "\u276f\xa0\x1b[2mcorre los tests\x1b[0m\r\n  \x1b[2my el lint\x1b[0m"
    assert classify(with_input(two_rows)).state == "unknown"


def test_a_screen_without_any_style_is_unknown() -> None:
    plain = re.sub(r"\x1b\[[0-9;:?]*[A-Za-z]", "", REAL)
    assert "\x1b" not in plain
    assert classify(plain).state == "unknown"


def test_the_session_title_in_the_top_rule_is_still_the_box() -> None:
    rows = REAL.split("\n")
    top = next(i for i, row in enumerate(rows) if INPUT_ROW in row) - 1
    rows[top] = rows[top].replace("─" * 30, "─" * 10 + " Suma y resta " + "─" * 6, 1)
    assert classify("\n".join(rows)).state == "suggestion"


@pytest.mark.parametrize(
    "below",
    [
        "  \u203a Option one",  # a choice under the box
        "│ ! npm run deploy",  # another box
        "─" * 40,  # another rule
        "\n".join(["  línea"] * 5),  # more rows than a footer has
    ],
)
def test_unknown_rows_below_the_box_are_unknown(below: str) -> None:
    rows = REAL.split("\n")
    assert classify("\n".join([*rows, below])).state == "unknown"


AGENT = {"agent": "claude", "agent_status": "idle", "focused": False, "state_change_seq": 221}
PANE = {"pane_id": "w2C:p11", "scroll": {"max_offset_from_bottom": 0, "offset_from_bottom": 0}}
SUGGESTION = Composer("suggestion", "dim")


@pytest.mark.parametrize("state", ["empty", "draft", "suggestion"])
def test_an_unchanged_session_keeps_what_the_screen_shows(state: str) -> None:
    reading = Composer(state, "from the screen")
    assert settle(reading, AGENT, PANE, dict(AGENT)) == reading


def test_a_suggestion_needs_an_idle_session() -> None:
    agent = AGENT | {"agent_status": "working"}
    assert settle(SUGGESTION, agent, PANE, agent).state == "unknown"


def test_a_suggestion_on_a_focused_session_counts() -> None:
    """The owner has the session on screen: its screen is the same, and one key they type makes
    the box a draft (NEX-149)."""
    agent = AGENT | {"focused": True}
    assert settle(classify(screen("suggestion-focused")), agent, PANE, agent).state == "suggestion"


def test_a_suggestion_after_a_turn_counts() -> None:
    agent = AGENT | {"agent_status": "done"}
    assert settle(SUGGESTION, agent, PANE, agent).state == "suggestion"


@pytest.mark.parametrize("state", ["empty", "draft", "suggestion"])
def test_a_pane_scrolled_up_is_unknown(state: str) -> None:
    pane = PANE | {"scroll": {"max_offset_from_bottom": 40, "offset_from_bottom": 12}}
    assert settle(Composer(state, ""), AGENT, pane, AGENT).state == "unknown"


@pytest.mark.parametrize(
    "change", [{"state_change_seq": 222}, {"focused": True}, {"agent_status": "working"}]
)
def test_a_session_that_changed_while_it_was_read_is_unknown(change: dict) -> None:
    assert settle(Composer("empty", ""), AGENT, PANE, AGENT | change).state == "unknown"


def test_a_dialog_below_an_old_box_is_a_dialog() -> None:
    dialog = [" Do you want to proceed?", " \u276f 1. Yes", "   2. No"]
    assert classify("\n".join([*REAL.split("\n"), *dialog])).state == "dialog"


def test_the_owner_s_footer_and_a_hint_above_the_box_are_claude_s() -> None:
    rows = REAL.split("\n")
    top = next(i for i, row in enumerate(rows) if INPUT_ROW in row) - 1
    mode = next(i for i, row in enumerate(rows) if "auto mode on" in row)
    rows[mode] = (
        "  \u23f5\u23f5 auto mode on (shift+tab to cycle) \u00b7 PR #48 \u00b7 \u2190 1 agent"
    )
    rows.insert(top, " " * 60 + "new task? /clear to save 120k tokens")
    assert classify("\n".join(rows)).state == "suggestion"


@pytest.mark.parametrize(("status", "state"), [("blocked", "dialog"), ("idle", "unknown")])
def test_a_dialog_counts_only_on_a_blocked_session(status: str, state: str) -> None:
    agent = AGENT | {"agent_status": status}
    assert settle(Composer("dialog", ""), agent, PANE, agent).state == state
