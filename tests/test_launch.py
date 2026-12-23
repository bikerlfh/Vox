"""Where `vox start` puts the App Server's socket: a directory only the owner can use (NEX-151)."""

import os

import pytest

from vox import launch


@pytest.fixture
def runtime(monkeypatch, short_tmp):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(short_tmp))
    return short_tmp


def test_the_socket_directory_is_made_private(runtime):
    sock = launch.private_socket_path()
    assert sock == runtime / "vox" / "app-server.sock"
    assert sock.parent.stat().st_mode & 0o777 == 0o700


def test_a_socket_directory_open_to_others_is_refused(runtime):
    (runtime / "vox").mkdir()
    os.chmod(runtime / "vox", 0o750)  # noqa: S103 - the directory this test refuses
    with pytest.raises(launch.Failed, match="not a directory only you can use"):
        launch.private_socket_path()


def test_a_link_in_place_of_the_socket_directory_is_refused(runtime):
    (runtime / "elsewhere").mkdir(mode=0o700)
    (runtime / "vox").symlink_to(runtime / "elsewhere")
    with pytest.raises(launch.Failed, match="not a directory only you can use"):
        launch.private_socket_path()


def test_a_socket_path_too_long_for_a_unix_socket_is_refused(monkeypatch, runtime):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(runtime / ("x" * 100)))
    with pytest.raises(launch.Failed, match="longer than a Unix socket takes"):
        launch.private_socket_path()
    assert not (runtime / ("x" * 100)).exists()


def test_with_no_private_place_vox_says_what_is_missing(monkeypatch):
    monkeypatch.setattr(launch, "socket_path", lambda: None)
    with pytest.raises(launch.Failed, match="there is no private place for the socket"):
        launch.private_socket_path()
