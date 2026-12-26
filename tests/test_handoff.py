"""Two failed ``agent verify`` runs of one step write a handoff file."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from issue_flow import gitutils, handoff
from issue_flow.cli import app

pytestmark = pytest.mark.skipif(
    not gitutils.git_available(), reason="git is not on PATH"
)


@pytest.fixture
def work(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(gitutils, "GH", "gh-not-installed-for-tests")
    root = tmp_path / "work"
    current = root / ".issueflows" / "01-current-issues"
    current.mkdir(parents=True)
    (current / "issue7_original.md").write_text("# Issue #7: Mean\n", encoding="utf-8")
    command = f"{Path(sys.executable).as_posix()} -m pytest -p no:cacheprovider"
    (root / ".issueflows" / "config.toml").write_text(
        f'[issueflow]\ntest_command = "{command}"\n', encoding="utf-8"
    )
    (root / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    _attempt(root, 0)
    for args in (
        ["init", "--initial-branch=main"],
        ["config", "user.name", "Test"],
        ["config", "user.email", "test@example.com"],
        ["add", "."],
        ["commit", "-m", "Initial commit"],
        ["switch", "-c", "7-mean"],
    ):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    return root


def _attempt(root: Path, value: int) -> None:
    text = f"def test_value():\n    assert {{'v': {value}}} == {{'v': 9}}\n"
    # Another length each time: Python reuses bytecode of a same-size, same-second edit.
    (root / "test_value.py").write_text(text + "#" * value, encoding="utf-8")


def _run(root: Path, command: str) -> dict:
    result = CliRunner().invoke(app, ["agent", command, "-C", str(root), "--json"])
    return json.loads(result.stdout)


def _handoff(root: Path) -> Path:
    return handoff.handoff_path(root / ".issueflows" / "01-current-issues", 7)


def test_second_failed_attempt_writes_the_handoff(work: Path) -> None:
    first = _run(work, "verify")
    again = _run(work, "verify")
    assert (first["failures"], first["handoff"]) == (1, None)
    assert again["failures"] == 1, "the same code is not a new attempt"

    _attempt(work, 1)
    second = _run(work, "verify")
    assert second["failures"] == 2
    assert second["handoff"] == ".issueflows/01-current-issues/issue7_handoff.md"
    text = _handoff(work).read_text(encoding="utf-8")
    assert "Failed step: full suite: exit code 1 (1 failed)" in text
    assert "assert {'v': 1} == {'v': 9}" in text
    assert "`7-mean`" in text and "test_value.py" in text
    assert "## What was tried" in text


def test_new_session_sees_it_and_gets_new_attempts(work: Path) -> None:
    for value in (1, 2):
        _attempt(work, value)
        _run(work, "verify")
    brief = _run(work, "brief")
    assert brief["handoff"].endswith("issue7_handoff.md")
    assert any("read .issueflows" in note for note in brief["notes"])

    path = _handoff(work)
    notes = path.read_text(encoding="utf-8") + "- tried a mock\n"
    path.write_text(notes, encoding="utf-8")
    _attempt(work, 3)
    assert _run(work, "verify")["handoff"] is None
    _attempt(work, 4)
    assert _run(work, "verify")["handoff"] is not None
    text = path.read_text(encoding="utf-8")
    assert "tried a mock" in text
    assert "{'v': 4}" in text and "{'v': 2}" not in text


def test_passing_resolves_the_handoff_and_resets_the_count(work: Path) -> None:
    for value in (1, 2, 9):
        _attempt(work, value)
        payload = _run(work, "verify")
    assert payload["state"] == "passed"
    assert handoff.RESOLVED in _handoff(work).read_text(encoding="utf-8")
    assert _run(work, "brief")["handoff"] is None
    _attempt(work, 3)
    assert _run(work, "verify")["failures"] == 1


def test_another_branch_or_step_starts_a_new_count() -> None:
    previous = {
        "passed": False,
        "branch": "7-a",
        "failed_step": "full suite",
        "failures": 1,
        "failed_hash": "x",
    }

    def count(step: str = "full suite", branch: str = "7-a") -> int:
        return handoff.count_failures(previous, step=step, code_hash="y", branch=branch)

    assert count() == 2
    assert count(branch="8-b") == 1
    assert count(step="changed tests") == 1


def test_a_run_that_changed_files_does_not_reset_the_count(work: Path) -> None:
    written = work / "written_by_test.txt"

    def inconclusive_run() -> None:
        (work / "test_value.py").write_text(
            "from pathlib import Path\n\n\ndef test_value():\n"
            f"    Path({written.name!r}).write_text('x')\n",
            encoding="utf-8",
        )
        assert _run(work, "verify")["state"] != "passed"
        written.unlink()

    _attempt(work, 1)
    assert _run(work, "verify")["failures"] == 1

    inconclusive_run()
    _attempt(work, 1)
    assert _run(work, "verify")["failures"] == 1, "the same failing code again"

    inconclusive_run()
    _attempt(work, 2)
    assert _run(work, "verify")["failures"] == 2
