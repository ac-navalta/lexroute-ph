"""Notebooks stay thin: install at a git tag, print the GPU, call one lexroute command."""

import json
import re
from pathlib import Path

import pytest

NOTEBOOKS = sorted((Path(__file__).resolve().parents[2] / "notebooks").glob("*.ipynb"))
MAX_CELL_LINES = 12


def _code_cells(path):
    nb = json.loads(path.read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
    return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


def test_template_exists():
    assert any(p.name == "colab_template.ipynb" for p in NOTEBOOKS)


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.name)
def test_notebook_is_thin(path):
    cells = _code_cells(path)
    src = "\n".join(cells)
    # Installs the package from git at a tag variable, never a branch.
    assert re.search(r"pip install .*git\+https://.*@\{TAG\}", src)
    tag = re.search(r'^TAG = "([^"]+)"', src, re.MULTILINE).group(1)
    assert tag not in ("main", "master") and not tag.startswith("claude/")
    assert "nvidia-smi" in src
    # Exactly one lexroute command, and no project logic in cells.
    assert len(re.findall(r"^!lexroute ", src, re.MULTILINE)) == 1
    assert "def " not in src and "import lexroute." not in src
    assert all(len(c.splitlines()) <= MAX_CELL_LINES for c in cells)
    # No outputs saved into git.
    nb = json.loads(path.read_text(encoding="utf-8"))
    assert all(not c.get("outputs") for c in nb["cells"] if c["cell_type"] == "code")
