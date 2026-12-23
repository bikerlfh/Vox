"""`vox wait`: the first notice between `herdr agent list` results, said in one JSON line (NEX-145).

The captures are those of `test_watch.py`, which says where each comes from.
"""

import json
from pathlib import Path

import pytest

from vox import wait, watch
from vox.watch import Notice

AGENT_LISTS = Path(__file__).parent / "agent_lists"


def agents(capture: str) -> list[dict]:
    return json.loads((AGENT_LISTS / f"{capture}.json").read_text())["result"]["agents"]


@pytest.fixture(autouse=True)
def no_herdr(monkeypatch):
    """No test reaches the real Herdr; `herdr tab get` fails as if Herdr were not installed."""

    def herdr(*args, **kwargs):
        raise FileNotFoundError("no herdr in the tests")

    monkeypatch.setattr(watch, "herdr", herdr)
    monkeypatch.delenv("HERDR_TAB_ID", raising=False)


def run(monkeypatch, capsys, results: list, timeout: float | None = None):
    """`wait()` with one `herdr agent list` result per poll: a capture's name, a list, or an
    exception it raises. Each poll takes POLL_SECONDS of a fake clock. Returns what `wait()`
    returned and the JSON line it printed, or None."""
    queue = list(results)
    clock = [0.0]

    def agent_list() -> list[dict]:
        if not queue:
            raise AssertionError("wait() read more lists than the test gives")
        result = queue.pop(0)
        if isinstance(result, Exception):
            raise result
        return agents(result) if isinstance(result, str) else result

    def sleep(seconds: float) -> None:
        clock[0] += seconds

    monkeypatch.setattr(wait, "agent_list", agent_list)
    monkeypatch.setattr(wait.time, "sleep", sleep)
    monkeypatch.setattr(wait.time, "monotonic", lambda: clock[0])
    returned = wait.wait(timeout)
    out = capsys.readouterr().out
    return returned, (json.loads(out) if out else None)


def test_a_session_that_finishes_is_said_and_wait_ends(monkeypatch, capsys):
    returned, line = run(monkeypatch, capsys, ["02-working", "03-blocked"])
    assert returned is True
    assert line == {
        "say": "Claude is waiting for your answer in the session «Probe de scratchpad con touch» "
        "in the project Vox.",
        "notices": [
            {
                "session": "w27:p5",
                "agent": "Claude",
                "state": "blocked",
                "title": "Probe de scratchpad con touch",
                "project": "Vox",
            }
        ],
    }


def test_a_named_session_is_given_by_its_name_for_commands(monkeypatch, capsys):
    _, line = run(monkeypatch, capsys, ["08-named-working-after-answer", "09-named-done"])
    assert line["say"] == (
        "Claude finished the session «Probe de scratchpad con touch» in the project Vox."
    )
    assert line["notices"][0]["session"] == "vox-probe"
    assert "vox-probe" not in line["say"]


def test_it_waits_through_lists_with_nothing_to_tell(monkeypatch, capsys):
    returned, line = run(
        monkeypatch, capsys, ["02-working", "02-working", "02-working", "03-blocked"]
    )
    assert returned is True
    assert line["notices"][0]["state"] == "blocked"


def test_a_session_already_done_at_the_start_is_not_told(monkeypatch, capsys):
    returned, line = run(monkeypatch, capsys, ["04-done", "04-done", "04-done"], timeout=6)
    assert (returned, line) == (False, None)


def test_a_short_turn_from_idle_to_idle_on_screen_is_told(monkeypatch, capsys):
    # A turn of 1 s ends between two polls: `working` is never read, and on screen Herdr shows
    # `idle`, not `done`. Only `completion_seq` moved (NEX-134).
    seen = agents("16-on-screen-finished")
    earlier = [{**agent, "completion_seq": agent["completion_seq"] - 3} for agent in seen]
    _, line = run(monkeypatch, capsys, [earlier, seen])
    assert [n["state"] for n in line["notices"]] == ["done"]


def test_a_list_that_fails_meanwhile_loses_no_notice(monkeypatch, capsys):
    failed = OSError("herdr: socket not ready")
    returned, line = run(
        monkeypatch, capsys, ["15-on-screen-working", failed, "16-on-screen-finished"]
    )
    assert returned is True
    assert line["notices"][0]["state"] == "done"


def test_a_list_that_cannot_be_read_at_the_start_is_an_error(monkeypatch, capsys):
    with pytest.raises(wait.Failed, match="cannot read herdr agent list"):
        run(monkeypatch, capsys, [OSError("herdr: no server")])


def test_the_codex_of_vox_is_left_out(monkeypatch, capsys):
    _, line = run(monkeypatch, capsys, ["11-other-agents-idle", "12-other-agents-done"])
    assert "vox-codex" not in [n["session"] for n in line["notices"]]
    assert line["say"].endswith("OpenCode finished a session in the project me.")


def test_stdout_holds_only_the_answer_when_a_tab_cannot_be_read(monkeypatch, capsys):
    # `herdr tab get` fails here (see `no_herdr`): the watcher logs it, on stderr for `vox wait`.
    _, line = run(monkeypatch, capsys, ["02-working", "03-blocked"])
    assert line is not None


def test_the_owner_hears_the_watcher_s_sentence(monkeypatch, capsys):
    """NEX-150: one sentence, the watcher's, in English, for both hosts; Claude says it in the
    owner's language."""
    _, line = run(monkeypatch, capsys, ["11-other-agents-idle", "12-other-agents-done"])
    found = [
        Notice(typed="", agent=n["agent"], state=n["state"], where=n["title"], project=n["project"])
        for n in line["notices"]
    ]
    assert line["say"] == watch.heard(found)
