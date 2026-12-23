"""`vox log`: Vox's session log of the sessions it handles (NEX-147, NEX-150).

The format tests read and write text only. The other tests fake Herdr with small agent lists and
the captures of `test_watch.py`, and keep the session log under `tmp_path`.
"""

import dataclasses
import json
import multiprocessing
import time
from datetime import datetime
from pathlib import Path

import pytest

from vox import cli, log, watch

AGENT_LISTS = Path(__file__).parent / "agent_lists"

EXAMPLE = """\
# Vox log

## Sessions

### ACME-493 · Claude in StoreAPI
- Session: storeapi-2 · claude · id f40c20ee-9e4e-4c7e-9115-612c1ab66baa · pane w2S:p5
- Task: ACME-493, quitar el endpoint viejo de facturas, sin hacer commit.
- Progress: terminó el cambio y pasan las pruebas.
- Pending: que revises el diff antes del commit.
- Updated: 2026-12-15 18:40

## Closed today (2026-12-15)

- ACME-500 · Claude in StoreAPI: abrió el PR. The session closed.
"""

# A log written before NEX-150, in Spanish: the new version reads it and writes it in English.
SPANISH = """\
# Bitácora de Vox

## Sesiones

### ACME-493 · Claude en StoreAPI
- Sesión: storeapi-2 · claude · id f40c20ee-9e4e-4c7e-9115-612c1ab66baa · panel w2S:p5
- Encargo: ACME-493, quitar el endpoint viejo de facturas, sin hacer commit.
- En qué va: terminó el cambio y pasan las pruebas.
- Pendiente: que revises el diff antes del commit.
- Actualizado: 2026-12-15 18:40

## Cerradas hoy (2026-12-15)

- ACME-500 · Claude en StoreAPI: abrió el PR. Se cerró la sesión.
- ACME-488 · Claude en ShopPortalAPI: dejó listo el webhook. La diste por terminada. \
Pendiente: probarlo en staging.
"""


# The format


def test_the_spec_example_round_trips():
    session_log = log.parse(EXAMPLE)
    assert session_log.blocks == [
        log.Block(
            heading="ACME-493 · Claude in StoreAPI",
            name="storeapi-2",
            kind="claude",
            session_id="f40c20ee-9e4e-4c7e-9115-612c1ab66baa",
            pane="w2S:p5",
            task="ACME-493, quitar el endpoint viejo de facturas, sin hacer commit.",
            progress="terminó el cambio y pasan las pruebas.",
            pending="que revises el diff antes del commit.",
            updated="2026-12-15 18:40",
        )
    ]
    assert session_log.closed == ["ACME-500 · Claude in StoreAPI: abrió el PR. The session closed."]
    assert session_log.closed_on == "2026-12-15"
    assert log.render(session_log) == EXAMPLE


def test_a_block_without_name_or_id_or_fields_round_trips():
    text = (
        "# Vox log\n\n## Sessions\n\n### OpenCode in oc-proj\n- Session: opencode · pane w2C:pG\n"
    )
    session_log = log.parse(text)
    assert session_log.blocks == [
        log.Block(heading="OpenCode in oc-proj", kind="opencode", pane="w2C:pG")
    ]
    assert log.render(session_log) == text


def test_an_empty_log_renders_its_two_headings():
    assert log.render(log.SessionLog()) == "# Vox log\n\n## Sessions\n"
    assert log.parse("") == log.SessionLog()
    assert log.parse(log.render(log.SessionLog())) == log.SessionLog()


def test_blank_lines_trailing_spaces_and_no_final_newline_parse():
    """An editor's save, with the owner only reading, must not break the file."""
    messy = EXAMPLE.replace("\n", "  \n").replace("## Sessions", "\n\n## Sessions").rstrip("\n ")
    assert log.parse(messy) == log.parse(EXAMPLE)


def test_a_spanish_log_reads_as_the_english_one():
    """NEX-150: a log written before it keeps every block, value and closed line."""
    english = log.parse(SPANISH)
    # The heading keeps its "en" until Herdr writes it again.
    assert english.blocks == [
        dataclasses.replace(log.parse(EXAMPLE).blocks[0], heading="ACME-493 · Claude en StoreAPI")
    ]
    assert english.closed == [
        "ACME-500 · Claude en StoreAPI: abrió el PR. The session closed.",
        "ACME-488 · Claude en ShopPortalAPI: dejó listo el webhook. The owner marked it "
        "finished. Pending: probarlo en staging.",
    ]
    assert english.closed_on == "2026-12-15"
    assert log.render(english) == (
        "# Vox log\n\n## Sessions\n\n### ACME-493 · Claude en StoreAPI\n"
        "- Session: storeapi-2 · claude · id f40c20ee-9e4e-4c7e-9115-612c1ab66baa · pane w2S:p5\n"
        "- Task: ACME-493, quitar el endpoint viejo de facturas, sin hacer commit.\n"
        "- Progress: terminó el cambio y pasan las pruebas.\n"
        "- Pending: que revises el diff antes del commit.\n"
        "- Updated: 2026-12-15 18:40\n\n"
        "## Closed today (2026-12-15)\n\n"
        "- ACME-500 · Claude en StoreAPI: abrió el PR. The session closed.\n"
        "- ACME-488 · Claude en ShopPortalAPI: dejó listo el webhook. The owner marked it "
        "finished. Pending: probarlo en staging.\n"
    )


def test_an_editor_s_save_of_a_spanish_log_still_reads():
    messy = SPANISH.replace("\n", "  \n").replace("## Sesiones", "\n\n## Sesiones").rstrip("\n ")
    assert log.parse(messy) == log.parse(SPANISH)


def test_english_closed_lines_are_never_translated():
    text = EXAMPLE.replace("The session closed.", "Se cerró la sesión. Pendiente: x")
    assert log.parse(text).closed == [
        "ACME-500 · Claude in StoreAPI: abrió el PR. Se cerró la sesión. Pendiente: x"
    ]


def test_only_the_reason_s_pendiente_becomes_pending():
    """A `Pendiente:` in a value, before the reason, stays as the value said it."""
    text = SPANISH.replace("abrió el PR.", "Pendiente: nada.")
    assert log.parse(text).closed[0] == (
        "ACME-500 · Claude en StoreAPI: Pendiente: nada. The session closed."
    )


def test_a_value_that_looks_like_the_format_stays_in_its_field():
    block = log.Block(
        heading="X · Claude in P",
        kind="claude",
        pane="w1:p1",
        task="### Y - Session: claude · pane w9:p9",
        progress="## Closed today (2026-01-01)",
    )
    session_log = log.SessionLog(blocks=[block])
    assert log.parse(log.render(session_log)) == session_log


HEAD = "# Vox log\n\n## Sessions\n\n"  # lines 1 to 4


@pytest.mark.parametrize(
    ("text", "line"),
    [
        ("## Sessions\n", 1),
        (HEAD + "### X\n- Session: claude · pane w1:p1\n- Nota: x\n", 7),
        (HEAD + "### X\n- Task: y\n", 5),
        (HEAD + "### X\n- Session: claude · pane w1:p1\n- Task: a\n- Task: b\n", 8),
        ("# Vox log\n\ntexto suelto\n", 3),
        (HEAD + "- Task: sin sesión\n", 5),
        (HEAD + "### X\n- Session: claude · pane w1:p1\n\n## Closed today\n", 8),
        (HEAD + "### X\n- Session: claude\n", 6),
        (HEAD + "## Otra cosa\n", 5),
    ],
)
def test_a_broken_file_fails_with_its_line(text, line):
    with pytest.raises(log.Failed, match=f"line {line}:"):
        log.parse(text)


# Herdr, `set`, `close` and the lock

NOW = datetime(2026, 12, 15, 18, 40)
LATER = datetime(2026, 12, 15, 19, 5)
TOMORROW = datetime(2026, 12, 16, 9, 0)
SESSION = "f40c20ee-9e4e-4c7e-9115-612c1ab66baa"
MOBILE_TAB = {"tab_id": "w2S:t5", "label": "ACME-493", "pane_count": 1}


@pytest.fixture(autouse=True)
def no_herdr(monkeypatch, tmp_path):
    """No test reaches the real Herdr or the owner's session log."""

    def herdr(*args, **kwargs):
        raise FileNotFoundError("no herdr in the tests")

    monkeypatch.setattr(watch, "herdr", herdr)
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("HERDR_TAB_ID", raising=False)


def agent(
    name: str | None = "storeapi-2",
    pane: str = "w2S:p5",
    tab: str = "w2S:t5",
    session: str | None = SESSION,
    kind: str = "claude",
    cwd: str = "/home/me/work/acme/StoreAPI",
) -> dict:
    found = {"agent": kind, "agent_status": "idle", "cwd": cwd, "pane_id": pane, "tab_id": tab}
    if name:
        found["name"] = name
    if session:
        found["agent_session"] = {"agent": kind, "kind": "id", "value": session}
    return found


def herdr_lists(monkeypatch, agents: list[dict], tabs: list[dict] = (MOBILE_TAB,)) -> None:
    by_id = {tab["tab_id"]: tab for tab in tabs}
    monkeypatch.setattr(watch, "agent_list", lambda: agents)
    monkeypatch.setattr(watch, "tab_info", lambda tab_id: by_id.get(tab_id))


def capture(name: str) -> list[dict]:
    return json.loads((AGENT_LISTS / f"{name}.json").read_text())["result"]["agents"]


def written() -> log.SessionLog:
    return log.parse(log.path().read_text())


def test_set_creates_a_block_from_herdr(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    log.set_session("storeapi-2", task="ACME-493", now=NOW)
    assert log.path().read_text() == (
        "# Vox log\n\n## Sessions\n\n### ACME-493 · Claude in StoreAPI\n"
        f"- Session: storeapi-2 · claude · id {SESSION} · pane w2S:p5\n"
        "- Task: ACME-493\n- Updated: 2026-12-15 18:40\n"
    )


def test_set_changes_only_the_options_given_and_an_empty_one_removes_its_field(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    log.set_session("storeapi-2", task="ACME-493", progress="empezó", pending="revisar", now=NOW)
    log.set_session("storeapi-2", progress="pasan las pruebas", pending="", now=LATER)
    [block] = written().blocks
    assert (block.task, block.progress, block.pending) == ("ACME-493", "pasan las pruebas", "")
    assert block.updated == "2026-12-15 19:05"


def test_set_by_pane_id_of_a_session_opened_by_hand(monkeypatch):
    herdr_lists(monkeypatch, [agent(name=None)])
    log.set_session("w2S:p5", task="ACME-493", now=NOW)
    assert f"- Session: claude · id {SESSION} · pane w2S:p5\n" in log.path().read_text()


def test_set_makes_a_value_one_line(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    log.set_session("storeapi-2", task="  quitar\n  el endpoint\tviejo ", now=NOW)
    assert written().blocks[0].task == "quitar el endpoint viejo"


def test_set_takes_200_characters_and_refuses_more(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    log.set_session("storeapi-2", progress="a" * 200, now=NOW)
    before = log.path().read_text()
    with pytest.raises(log.Refused, match="--progress"):
        log.set_session("storeapi-2", progress="a" * 201, now=LATER)
    assert log.path().read_text() == before


def test_set_refuses_no_option(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    with pytest.raises(log.Refused):
        log.set_session("storeapi-2", now=NOW)
    assert not log.path().exists()


def test_set_refuses_a_session_herdr_does_not_list(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    with pytest.raises(log.Refused, match="portal"):
        log.set_session("portal", task="x", now=NOW)
    assert not log.path().exists()


def test_set_refuses_vox_codex_and_its_tab(monkeypatch):
    """Claude Desktop has no HERDR_TAB_ID: Vox's tab is the one of `vox-codex`, which also holds
    its App Server, a Codex with no name (`w2K:p2`)."""
    herdr_lists(monkeypatch, capture("13-vox-workspace"), tabs=[])
    for own in ("vox-codex", "w2K:p2"):
        with pytest.raises(log.Refused, match="Vox"):
            log.set_session(own, task="x", now=NOW)
    log.set_session("w2C:pG", task="borrar probe.txt", now=NOW)
    assert [block.pane for block in written().blocks] == ["w2C:pG"]


def test_set_refuses_an_agent_in_herdr_tab_id(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    monkeypatch.setenv("HERDR_TAB_ID", "w2S:t5")
    with pytest.raises(log.Refused, match="Vox"):
        log.set_session("storeapi-2", task="x", now=NOW)


def test_close_moves_the_block_with_its_reason(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    log.set_session("storeapi-2", task="ACME-493", progress="terminó el cambio.", now=NOW)
    log.close_session("storeapi-2", now=LATER)
    session_log = written()
    assert session_log.blocks == []
    assert session_log.closed == [
        "ACME-493 · Claude in StoreAPI: terminó el cambio. The owner marked it finished."
    ]
    assert session_log.closed_on == "2026-12-15"


def test_a_closed_session_keeps_its_pending_item(monkeypatch):
    # The owner's decision after the live try (2026-12-15): what waited on them must not leave
    # with the session, above all when its tab was closed by hand and nobody said a word.
    herdr_lists(
        monkeypatch, [agent(), agent(name="portal", pane="w1:p1", tab="w1:t1", session="b")]
    )
    log.set_session("storeapi-2", task="ACME-493", pending="enviar a Marta el borrador.", now=NOW)
    log.set_session("portal", progress="abrió el PR", pending="que revises el PR", now=NOW)
    log.close_session("storeapi-2", now=LATER)
    herdr_lists(monkeypatch, [agent()])
    log.show(now=LATER)
    assert written().closed == [
        "ACME-493 · Claude in StoreAPI: ACME-493. The owner marked it finished. "
        "Pending: enviar a Marta el borrador.",
        "Claude in StoreAPI: abrió el PR. The session closed. Pending: que revises el PR",
    ]


def test_close_of_a_session_without_block_changes_nothing(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    log.close_session("storeapi-2", now=NOW)
    assert not log.path().exists()


def test_a_session_gone_from_herdr_is_closed(monkeypatch):
    herdr_lists(
        monkeypatch, [agent(), agent(name="portal", pane="w1:p1", tab="w1:t1", session="b")]
    )
    log.set_session("storeapi-2", task="ACME-493", progress="abrió el PR", now=NOW)
    log.set_session("portal", now=NOW, pending="")
    herdr_lists(monkeypatch, [])
    shown = log.show(now=LATER)
    assert shown == log.path().read_text()
    assert written().blocks == []
    assert written().closed == [
        "ACME-493 · Claude in StoreAPI: abrió el PR. The session closed.",
        "Claude in StoreAPI: The session closed.",
    ]


def test_a_moved_pane_is_matched_by_its_id(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    log.set_session("storeapi-2", task="ACME-493", now=NOW)
    herdr_lists(monkeypatch, [agent(pane="w3:p1")])
    log.show(now=LATER)
    [block] = written().blocks
    assert (block.pane, block.task) == ("w3:p1", "ACME-493")


def test_a_new_id_in_the_same_pane_and_kind_is_kept(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    log.set_session("storeapi-2", task="ACME-493", now=NOW)
    herdr_lists(monkeypatch, [agent(session="after-clear")])
    log.show(now=LATER)
    [block] = written().blocks
    assert (block.session_id, block.task) == ("after-clear", "ACME-493")


def test_another_kind_in_the_pane_is_not_the_session(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    log.set_session("storeapi-2", task="ACME-493", now=NOW)
    herdr_lists(monkeypatch, [agent(kind="codex", session="other")])
    log.show(now=LATER)
    assert written().blocks == []
    assert written().closed == ["ACME-493 · Claude in StoreAPI: ACME-493. The session closed."]


def test_a_renamed_tab_changes_the_heading_and_not_updated(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    log.set_session("storeapi-2", task="ACME-493", now=NOW)
    herdr_lists(monkeypatch, [agent(name=None)], tabs=[{**MOBILE_TAB, "label": "Facturas"}])
    log.show(now=LATER)
    [block] = written().blocks
    assert (block.heading, block.name) == ("Facturas · Claude in StoreAPI", "")
    assert block.updated == "2026-12-15 18:40"


def test_yesterday_s_closed_sessions_are_emptied(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    log.set_session("storeapi-2", task="ACME-493", now=NOW)
    log.close_session("storeapi-2", now=NOW)
    assert written().closed
    log.show(now=TOMORROW)
    assert written() == log.SessionLog()


def test_show_with_no_file_and_nothing_to_change_creates_no_file(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    assert log.show(now=NOW) == "# Vox log\n\n## Sessions\n"
    assert not log.path().exists()


def test_show_fails_when_herdr_fails_and_changes_nothing(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    log.set_session("storeapi-2", task="ACME-493", now=NOW)
    before = log.path().read_text()

    def down():
        raise ValueError("no server")

    monkeypatch.setattr(watch, "agent_list", down)
    with pytest.raises(log.Failed, match="herdr agent list"):
        log.show(now=LATER)
    assert log.path().read_text() == before


def test_a_broken_file_is_left_as_it_is(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    log.path().parent.mkdir(parents=True)
    log.path().write_text("# Vox log\n\n## Sessions\n\nnota a mano\n")
    with pytest.raises(log.Failed, match=r"^log\.md line 5:"):
        log.set_session("storeapi-2", task="x", now=NOW)
    assert log.path().read_text().endswith("nota a mano\n")


def test_agents_without_pane_cwd_or_session_match_nothing(monkeypatch):
    """An entry Vox cannot read (NEX-132) is skipped, not the end of the command."""
    odd = [{"agent": "claude", "name": "nopane"}, {"agent": "claude", "pane_id": "w9:p9"}]
    herdr_lists(monkeypatch, [*odd, agent()])
    log.set_session("storeapi-2", task="ACME-493", now=NOW)
    with pytest.raises(log.Refused):
        log.set_session("nopane", task="x", now=NOW)
    log.set_session("w9:p9", task="y", now=NOW)
    assert [block.heading for block in written().blocks] == [
        "ACME-493 · Claude in StoreAPI",
        "Claude",
    ]


def test_a_null_agent_session_gives_no_id(monkeypatch):
    herdr_lists(monkeypatch, [{**agent(session=None), "agent_session": None}])
    log.set_session("storeapi-2", task="x", now=NOW)
    assert "- Session: storeapi-2 · claude · pane w2S:p5\n" in log.path().read_text()


@pytest.mark.parametrize("xdg", [None, ""])
def test_the_file_goes_to_local_state_without_xdg_state_home(monkeypatch, tmp_path, xdg):
    if xdg is None:
        monkeypatch.delenv("XDG_STATE_HOME")
    else:
        monkeypatch.setenv("XDG_STATE_HOME", xdg)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert log.path() == tmp_path / ".local" / "state" / "vox" / "log.md"
    assert log.old_path() == tmp_path / ".local" / "state" / "vox" / "bitacora.md"


# The move from `bitacora.md`, the file before NEX-150


def old_file(text: str) -> Path:
    log.path().parent.mkdir(parents=True, exist_ok=True)
    log.old_path().write_text(text)
    log.old_path().with_name("bitacora.lock").touch()
    return log.old_path()


def test_vox_log_moves_a_spanish_bitacora_to_log_md(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    old_file(SPANISH)
    log.show(now=NOW)
    text = log.path().read_text()
    assert text.startswith("# Vox log\n\n## Sessions\n\n### ACME-493 · Claude in StoreAPI\n")
    assert "- Task: ACME-493, quitar el endpoint viejo de facturas, sin hacer commit.\n" in text
    assert "- Progress: terminó el cambio y pasan las pruebas.\n" in text
    assert "- Pending: que revises el diff antes del commit.\n" in text
    assert "- Updated: 2026-12-15 18:40\n" in text
    assert "- ACME-500 · Claude en StoreAPI: abrió el PR. The session closed.\n" in text
    assert (
        "- ACME-488 · Claude en ShopPortalAPI: dejó listo el webhook. The owner marked it "
        "finished. Pending: probarlo en staging.\n"
    ) in text
    assert not log.old_path().exists()
    assert not log.old_path().with_name("bitacora.lock").exists()


def test_set_as_the_first_command_moves_and_keeps_the_old_blocks(monkeypatch):
    herdr_lists(
        monkeypatch, [agent(), agent(name="portal", pane="w1:p1", tab="w1:t1", session="b")]
    )
    old_file(SPANISH)
    log.set_session("portal", task="tarea nueva", now=NOW)
    assert [(block.name, block.task) for block in written().blocks] == [
        ("storeapi-2", "ACME-493, quitar el endpoint viejo de facturas, sin hacer commit."),
        ("portal", "tarea nueva"),
    ]
    assert not log.old_path().exists()


def test_an_empty_bitacora_becomes_the_empty_log(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    old_file("")
    log.show(now=NOW)
    assert log.path().read_text() == "# Vox log\n\n## Sessions\n"
    assert not log.old_path().exists()


def test_yesterday_s_spanish_closed_lines_go_in_the_move(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    old_file(SPANISH)
    log.show(now=TOMORROW)
    text = log.path().read_text()
    assert "Closed today" not in text
    assert "ACME-488" not in text


def test_with_both_files_log_md_wins_and_bitacora_stays(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    log.set_session("storeapi-2", task="nuevo", now=NOW)
    old_file(SPANISH)
    log.show(now=NOW)
    assert written().blocks[0].task == "nuevo"
    assert log.old_path().read_text() == SPANISH


def test_a_broken_bitacora_fails_by_its_name_and_moves_nothing(monkeypatch):
    herdr_lists(monkeypatch, [agent()])
    old_file("# Bitácora de Vox\n\n## Sesiones\n\nnota a mano\n")
    with pytest.raises(log.Failed, match=r"^bitacora\.md line 5:"):
        log.show(now=NOW)
    assert not log.path().exists()
    assert log.old_path().read_text().endswith("nota a mano\n")


def test_herdr_down_during_the_move_changes_nothing(monkeypatch):
    def down():
        raise ValueError("no server")

    monkeypatch.setattr(watch, "agent_list", down)
    old_file(SPANISH)
    with pytest.raises(log.Failed):
        log.show(now=NOW)
    assert not log.path().exists()
    assert log.old_path().read_text() == SPANISH


def write_progress(name: str, start) -> None:
    start.wait()
    for turn in range(100):
        log.set_session(name, progress=f"vuelta {turn}", now=NOW)


def test_two_writers_lose_nothing(monkeypatch):
    """Vox in Codex and in Claude Desktop may write at once: each changes its own block on the
    latest file, under the lock."""
    herdr_lists(
        monkeypatch, [agent(), agent(name="portal", pane="w1:p1", tab="w1:t1", session="b")]
    )
    fork = multiprocessing.get_context("fork")
    start = fork.Barrier(2)
    writers = [
        fork.Process(target=write_progress, args=(name, start), daemon=True)
        for name in ("storeapi-2", "portal")
    ]
    for writer in writers:
        writer.start()
    for writer in writers:
        writer.join(30)
    assert [writer.exitcode for writer in writers] == [0, 0]
    assert sorted((b.name, b.progress) for b in written().blocks) == [
        ("portal", "vuelta 99"),
        ("storeapi-2", "vuelta 99"),
    ]


def write_task_when(go) -> None:
    go.wait()
    log.set_session("storeapi-2", task="x", now=NOW)


def test_a_writer_waits_for_the_lock(monkeypatch):
    """The writer starts before the test takes the lock: a child forked while it is held would
    inherit the lock's descriptor, and the lock would never be released."""
    herdr_lists(monkeypatch, [agent()])
    log.path().parent.mkdir(parents=True)
    fork = multiprocessing.get_context("fork")
    go = fork.Event()
    writer = fork.Process(target=write_task_when, args=(go,), daemon=True)
    writer.start()
    with log.locked(log.path().with_name("log.lock")):
        go.set()
        writer.join(0.5)
        assert writer.is_alive()
        assert not log.path().exists()
    writer.join(10)
    assert writer.exitcode == 0
    assert written().blocks[0].task == "x"


def test_two_blocks_never_claim_one_agent(monkeypatch):
    """Review finding: session Y resumed in the pane of a closed session X must not take X's
    block, task and pending item with it."""
    herdr_lists(
        monkeypatch,
        [agent(name="a", pane="w1:p5", session="X"), agent(name="b", pane="w1:p7", session="Y")],
        tabs=[],
    )
    log.set_session("a", task="tarea A", pending="revisar A", now=NOW)
    log.set_session("b", task="tarea B", now=NOW)
    herdr_lists(monkeypatch, [agent(name="b", pane="w1:p5", session="Y")], tabs=[])
    log.set_session("b", progress="avance de B", now=LATER)
    session_log = written()
    assert [(block.task, block.progress, block.pending) for block in session_log.blocks] == [
        ("tarea B", "avance de B", "")
    ]
    assert session_log.closed == [
        "Claude in StoreAPI: tarea A. The session closed. Pending: revisar A"
    ]


def test_updated_follows_the_task_and_the_progress_not_the_pending_item(monkeypatch):
    """`Updated` says how old `Progress` is: an owner's decision does not make it newer."""
    herdr_lists(monkeypatch, [agent()])
    log.set_session("storeapi-2", task="ACME-493", progress="empezó", now=NOW)
    log.set_session("storeapi-2", pending="revisar el diff", now=LATER)
    assert written().blocks[0].updated == "2026-12-15 18:40"
    log.set_session("storeapi-2", task="ACME-494", progress="", now=LATER)
    assert written().blocks[0].updated == "2026-12-15 19:05"


def test_a_writer_that_waited_reads_herdr_after_the_lock(monkeypatch, tmp_path):
    """Review finding: a list read before the lock is older than what the other Vox wrote
    meanwhile, and closed the block it had just created."""
    listing = tmp_path / "agents.json"
    mobile, portal = agent(), agent(name="portal", pane="w1:p1", tab="w1:t1", session="b")
    listing.write_text(json.dumps([mobile]))
    monkeypatch.setattr(watch, "agent_list", lambda: json.loads(listing.read_text()))
    monkeypatch.setattr(watch, "tab_info", lambda tab_id: None)
    log.path().parent.mkdir(parents=True)
    fork = multiprocessing.get_context("fork")
    go = fork.Event()
    writer = fork.Process(target=write_task_when, args=(go,), daemon=True)
    writer.start()
    with log.locked(log.path().with_name("log.lock")):
        go.set()
        time.sleep(0.3)  # long enough for the writer to read Herdr, if it does before the lock
        listing.write_text(json.dumps([mobile, portal]))
        other = log.Block(
            heading="Claude in StoreAPI", kind="claude", pane="w1:p1", name="portal",
            session_id="b", task="nueva",
        )  # fmt: skip
        log.path().write_text(log.render(log.SessionLog(blocks=[other])))
    writer.join(10)
    assert writer.exitcode == 0
    assert sorted(block.name for block in written().blocks) == ["portal", "storeapi-2"]


# The command line


def test_cli_log_prints_the_log(monkeypatch, capsys):
    herdr_lists(monkeypatch, [agent()])
    log.set_session("storeapi-2", task="ACME-493", now=NOW)
    assert cli.main(["log"]) == 0
    assert capsys.readouterr().out == log.path().read_text()


def test_cli_log_set_and_close_print_nothing(monkeypatch, capsys):
    herdr_lists(monkeypatch, [agent()])
    argv = ["log", "set", "storeapi-2", "--task", "ACME-493", "--progress", "empezó"]
    assert cli.main([*argv, "--pending", "revisar"]) == 0
    [block] = written().blocks
    assert (block.task, block.progress, block.pending) == ("ACME-493", "empezó", "revisar")
    assert cli.main(["log", "close", "storeapi-2"]) == 0
    assert capsys.readouterr().out == ""
    assert written().blocks == []


def test_cli_log_set_refused_exits_2(monkeypatch, capsys):
    herdr_lists(monkeypatch, [agent()])
    assert cli.main(["log", "set", "portal", "--task", "x"]) == 2
    assert capsys.readouterr().err.startswith("vox: refused:")


def test_cli_log_fails_with_herdr_down_exits_1(monkeypatch, capsys):
    def down():
        raise ValueError("no server")

    monkeypatch.setattr(watch, "agent_list", down)
    assert cli.main(["log"]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert err.startswith("vox: error:")
