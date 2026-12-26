"""Integration tests for ``issue-flow agent verify`` on real git repos."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from issue_flow import gitutils, verify
from issue_flow.cli import app

pytestmark = pytest.mark.skipif(
    not gitutils.git_available(), reason="git is not on PATH"
)

PASSING = "def test_ok():\n    assert True\n"
FAILING = "def test_broken():\n    assert False\n"
ESSENTIAL = f"import pytest\n\n\n@pytest.mark.essential\n{PASSING}"


def _git(cwd: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    )
    return done.stdout.strip()


@pytest.fixture(autouse=True)
def _no_gh(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gitutils, "GH", "gh-not-installed-for-tests")


@pytest.fixture
def work(tmp_path: Path) -> Path:
    """Issue branch ``7-feature`` with one essential test already on ``main``."""
    root = tmp_path / "work"
    (root / "tests").mkdir(parents=True)
    (root / ".issueflows").mkdir()
    command = f"{Path(sys.executable).as_posix()} -m pytest -p no:cacheprovider"
    (root / ".issueflows" / "config.toml").write_text(
        f'[issueflow]\nessential_tests = true\ntest_command = "{command}"\n',
        encoding="utf-8",
    )
    (root / "pytest.ini").write_text(
        "[pytest]\nmarkers =\n    essential: gate\n", encoding="utf-8"
    )
    (root / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    (root / "module.py").write_text("VALUE = 1\n", encoding="utf-8")
    (root / "tests" / "test_core.py").write_text(ESSENTIAL, encoding="utf-8")
    _git(root, "init", "--initial-branch=main")
    _git(root, "config", "user.name", "Test")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "add", ".")
    _git(root, "commit", "-m", "Initial commit")
    _git(root, "switch", "-c", "7-feature")
    return root


def _verify(root: Path, *extra: str) -> tuple[int, dict]:
    result = CliRunner().invoke(
        app, ["agent", "verify", "-C", str(root), "--json", *extra]
    )
    return result.exit_code, json.loads(result.stdout)


def _labels(payload: dict) -> list[str]:
    return [step["label"] for step in payload["steps"]]


def test_only_essential_tests_run_when_no_test_changed(work: Path) -> None:
    exit_code, payload = _verify(work)

    assert exit_code == 0, payload
    assert _labels(payload) == ["essential tests"]
    assert payload["steps"][0]["counts"] == {"passed": 1}


@pytest.mark.parametrize("committed", [True, False])
def test_unmarked_failing_test_blocks(work: Path, committed: bool) -> None:
    (work / "tests" / "test_new.py").write_text(FAILING, encoding="utf-8")
    if committed:
        _git(work, "add", ".")
        _git(work, "commit", "-m", "Add a broken test")

    exit_code, payload = _verify(work)

    assert exit_code == 1
    assert _labels(payload) == ["essential tests", "changed tests"]
    assert payload["steps"][1]["counts"] == {"failed": 1}
    assert "test_broken" in payload["steps"][1]["output_tail"]


def test_no_essential_tests_is_a_failure_with_a_clear_message(work: Path) -> None:
    (work / "tests" / "test_core.py").write_text(PASSING, encoding="utf-8")

    exit_code, payload = _verify(work)

    assert exit_code == 1
    assert payload["steps"][0]["exit_code"] == verify.PYTEST_NO_TESTS
    assert "no tests ran" in payload["steps"][0]["problem"]


def test_changed_conftest_selects_its_folder(work: Path) -> None:
    (work / "tests" / "conftest.py").write_text("", encoding="utf-8")

    assert verify.changed_test_targets(work, "main") == ["tests"]


def test_deleted_test_file_is_not_a_target(work: Path) -> None:
    (work / "tests" / "test_core.py").unlink()

    assert verify.changed_test_targets(work, "main") == []


def test_full_option_runs_the_whole_suite(work: Path) -> None:
    exit_code, payload = _verify(work, "--full")

    assert exit_code == 0, payload
    assert _labels(payload) == ["full suite"]


def test_unknown_change_or_other_runner_falls_back_to_the_full_suite() -> None:
    pytest_argv = ["uv", "run", "pytest"]
    unknown = verify.plan_steps(
        pytest_argv, essential_marker="essential", changed_targets=None
    )
    other = verify.plan_steps(
        ["npm", "test"], essential_marker="essential", changed_targets=["a"]
    )
    assert [step.argv for step in unknown] == [pytest_argv]
    assert [step.argv for step in other] == [["npm", "test"]]


def test_missing_test_command_is_reported(tmp_path: Path) -> None:
    exit_code, payload = _verify(tmp_path)

    assert exit_code == 1
    assert "test_command" in payload["notes"][0]


def test_detects_uv_and_poetry(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").touch()
    assert verify.detect_test_command(tmp_path, "") == ["uv", "run", "pytest"]
    (tmp_path / "poetry.lock").touch()
    assert verify.detect_test_command(tmp_path, "") == ["poetry", "run", "pytest"]
    assert verify.detect_test_command(tmp_path, "npm test") == ["npm", "test"]
