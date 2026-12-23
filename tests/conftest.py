import tempfile
from pathlib import Path

import pytest


@pytest.fixture
def short_tmp():
    """A temporary folder with a path short enough for a Unix socket in it.

    macOS takes 104 bytes for a socket's path, and pytest's `tmp_path` there, under
    `/var/folders/…/pytest-of-<user>/`, can take most of them (NEX-151).
    """
    with tempfile.TemporaryDirectory(prefix="vox-") as folder:
        yield Path(folder)
