"""Vox's instructions put together from `common.md` and a host's slots (NEX-144)."""

import pytest

from vox import compose


@pytest.mark.parametrize("host", ["codex", "claude"])
def test_the_evaluations_read_what_the_host_gets(host):
    """Each host's SKILL.md for the evaluations is its instructions. `python -m vox.compose`."""
    assert compose.SKILL_FILES[host].read_text() == compose.skill(host)


def test_codex_body_has_no_slot_left():
    text = compose.body("codex")
    assert "{{" not in text
    assert "<!-- slot:" not in text


def write_parts(folder, common, host):
    (folder / "hosts").mkdir()
    (folder / "common.md").write_text(common)
    (folder / "hosts" / "test.md").write_text(host)


def test_slots_fill_inline_and_block(tmp_path, monkeypatch):
    monkeypatch.setattr(compose, "INSTRUCTIONS", tmp_path)
    write_parts(
        tmp_path,
        "# Title\n\n{{intro}}\n\nThe last {{notice}} you told.\n",
        "<!-- a comment -->\n\n<!-- slot: description -->\nDrive agents.\n\n"
        "<!-- slot: intro -->\nFirst line.\n\nSecond paragraph.\n\n"
        "<!-- slot: notice -->\n`[Vox]` line\n",
    )
    assert compose.body("test") == (
        "# Title\n\nFirst line.\n\nSecond paragraph.\n\nThe last `[Vox]` line you told.\n"
    )
    assert compose.skill("test").startswith("---\nname: vox\ndescription: Drive agents.\n---\n\n")


@pytest.mark.parametrize(
    ("host", "error"),
    [
        ("<!-- slot: description -->\nd\n", "does not fill intro"),
        (
            "<!-- slot: description -->\nd\n<!-- slot: intro -->\ni\n<!-- slot: other -->\no\n",
            "fills other, unused",
        ),
        (
            "<!-- slot: description -->\nd\n<!-- slot: intro -->\ni\n<!-- slot: intro -->\nj\n",
            "fills the slot intro twice",
        ),
    ],
)
def test_a_slot_missing_extra_or_twice_is_refused(tmp_path, monkeypatch, host, error):
    monkeypatch.setattr(compose, "INSTRUCTIONS", tmp_path)
    write_parts(tmp_path, "{{intro}}\n", host)
    with pytest.raises(compose.Unfilled, match=error):
        compose.body("test")


def test_claude_body_has_no_slot_left_and_nothing_of_codex():
    """Claude in Claude Desktop runs outside Herdr: no `[Vox]` lines, no pane of its own."""
    text = compose.body("claude")
    assert "{{" not in text
    assert "<!-- slot:" not in text
    assert "[Vox]" not in text
    assert "agent focus vox-codex" not in text
    assert "vox wait" in text


def test_instructions_end_with_the_roots_and_the_folder_of_vox_s_files(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    for host in ("codex", "claude"):
        text = compose.instructions(host)
        assert text.endswith(
            f"\n\nVox's roots: {compose.INSTRUCTIONS / 'roots.txt'}\n"
            f"Vox's folder: {compose.INSTRUCTIONS}\n"
        )


# The project roots: the owner's own file outside the repository, else the example that ships
# with Vox, which names no one's folders.
def test_the_owner_s_roots_file_wins_when_there_is_one(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    own = tmp_path / "vox" / "roots.txt"
    own.parent.mkdir()
    own.write_text("~/work\n")
    assert compose.roots_file() == own
    assert f"\nVox's roots: {own}\n" in compose.instructions("codex")


def test_without_xdg_config_home_the_roots_file_is_in_dot_config(monkeypatch, tmp_path):
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    own = tmp_path / ".config" / "vox" / "roots.txt"
    own.parent.mkdir(parents=True)
    own.write_text("~/work\n")
    assert compose.roots_file() == own


def test_without_the_owner_s_file_the_example_is_read(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert compose.roots_file() == compose.INSTRUCTIONS / "roots.txt"
    roots = [
        line for line in compose.roots_file().read_text().splitlines()
        if line and not line.startswith("#")
    ]  # fmt: skip
    assert roots == ["~/projects"]


@pytest.mark.parametrize("host", ["codex", "claude"])
def test_both_hosts_keep_the_session_log(host):
    """NEX-147: Vox reads its session log with `vox log` and writes it only through the
    command."""
    text = compose.body(host)
    assert "`vox log`" in text
    assert "vox log set" in text
    assert "vox log close" in text
    assert "no session registry" not in text


@pytest.mark.parametrize("host", ["codex", "claude"])
def test_a_new_task_clears_the_last_progress_and_pending_keeps_the_owner_s(host):
    """Review findings on NEX-147: a new task with the last one's progress looked fresh, and a
    read could erase what the owner took on."""
    text = compose.body(host)
    assert '--task "…" --progress ""' in text
    assert "`--pending` replaces the whole line" in text


@pytest.mark.parametrize("host", ["codex", "claude"])
def test_what_waited_on_a_closed_session_is_still_told(host):
    """The owner's decision after NEX-147's live try: a closed session's line keeps its
    `Pending`, and Vox tells it at start like an open block's."""
    text = compose.body(host)
    assert 'its blocks and of its lines in "Closed today"' in text
    assert "ends with `Pending: …`" in text


@pytest.mark.parametrize("host", ["codex", "claude"])
def test_both_hosts_follow_the_owner_s_language(host):
    """NEX-150: Vox talks in the owner's language and writes the log's values in it."""
    text = " ".join(compose.body(host).split())  # sentences wrap across lines
    assert "## The owner's language" in text
    assert ", in Spanish." not in text
    assert "else the language of the values in your session log; else English" in text
    assert "even though the log's labels and the command's sentences are in English" in text
    assert "and your own replies quoted here are examples in Spanish" in text
    assert "Bitácora" not in text
    assert "bitácora" not in text


def test_claude_says_a_notice_in_the_owner_s_language():
    """NEX-150: `vox wait` says the watcher's English sentence; Claude says it in the owner's
    language, adding nothing."""
    text = " ".join(compose.body("claude").split())  # sentences wrap across lines
    assert "`say` is the notice, in English" in text
    assert "reply with the `say` text in the owner's language and nothing else" in text
    assert "with the titles in «» and the project names as they are" in text
    assert "word for word" not in text
