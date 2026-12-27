"""The grader starts "python", as in its container. Many Macs have no program of that name.

So the tests put a "python" first on PATH that starts the Python that runs them. It is a small
script and not a link, since a link from outside a virtual environment does not use its packages.
"""
import os
import shlex
import sys
from pathlib import Path

import pytest


@pytest.fixture(scope="session", autouse=True)
def python_on_path(tmp_path_factory):
    folder = tmp_path_factory.mktemp("python_on_path")
    program = folder / "python"
    program.write_text(f'#!/bin/sh\nexec {shlex.quote(sys.executable)} "$@"\n')
    program.chmod(0o755)
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("PATH", os.pathsep.join([str(folder), str(Path(sys.executable).parent), os.environ.get("PATH", os.defpath)]))
        yield
