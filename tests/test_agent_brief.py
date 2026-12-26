"""``issue-flow agent brief``: one call that starts every lifecycle step."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from issue_flow import gitutils
from issue_flow.brief import MAX_SECTION_CHARS, plan_excerpt
from issue_flow.cli import app

PLAN = "# Plan\n\n## Goal\n\nAdd a mean.\n\n## Approach\n\nLong.\n\n## Open questions\n\n- None\n"


@pytest.fixture(autouse=True)
def _no_gh(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gitutils, "GH", "gh-not-installed-for-tests")


@pytest.fixture
def work(tmp_path: Path) -> Path:
    root = tmp_path / "work"
    current = root / ".issueflows" / "01-current-issues"
    current.mkdir(parents=True)
    (current / "issue7_original.md").write_text("# Issue #7: Mean\n", encoding="utf-8")
    (root / ".issueflows" / "config.toml").write_text(
        '[issueflow]\ntest_command = "make test"\n', encoding="utf-8"
    )
    for args in (
        ["init", "--initial-branch=main"],
        ["config", "user.name", "Test"],
        ["config", "user.email", "test@example.com"],
        ["remote", "add", "origin", "https://github.com/acme/tool.git"],
        ["add", "."],
        ["commit", "-m", "Initial commit"],
        ["switch", "-c", "7-mean"],
    ):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    return root


def _brief(root: Path, *args: str) -> tuple[int, dict]:
    result = CliRunner().invoke(
        app, ["agent", "brief", "-C", str(root), "--json", *args]
    )
    return result.exit_code, json.loads(result.stdout)


def test_brief_answers_what_a_step_needs(work: Path) -> None:
    plan = work / ".issueflows/01-current-issues/issue7_plan.md"
    plan.write_text(PLAN, encoding="utf-8")
    code, brief = _brief(work / ".issueflows")

    assert code == 0
    assert brief["project_root"] == str(work)
    assert (brief["repo"], brief["issue"], brief["branch"]) == (
        "acme/tool",
        7,
        "7-mean",
    )
    assert brief["test_command"] == "make test"
    assert brief["tests"]["state"] == "missing"
    assert brief["clean"] is False
    assert brief["next_command"] == "/iflow-build"
    assert brief["plan"] == {"goal": "Add a mean.", "open questions": "- None"}
    assert set(brief["files"]) == {"original", "plan"}


def test_ambiguous_issue_blocks_until_a_number_is_given(work: Path) -> None:
    current = work / ".issueflows/01-current-issues"
    (current / "issue8_original.md").write_text("# Issue #8: B\n", encoding="utf-8")
    subprocess.run(["git", "switch", "main"], cwd=work, check=True, capture_output=True)

    code, brief = _brief(work)
    assert code == 1
    assert "#7, #8" in brief["blockers"][0]
    code, brief = _brief(work, "8")
    assert (code, brief["issue"], brief["on_default_branch"]) == (0, 8, True)


def test_no_project_blocks(tmp_path: Path) -> None:
    code, brief = _brief(tmp_path)
    assert code == 1
    assert brief["project_root"] is None
    result = CliRunner().invoke(app, ["agent", "brief", "-C", str(tmp_path)])
    assert result.exit_code == 1
    assert "Blocked" in result.stdout


def test_long_plan_section_is_cut_and_says_so() -> None:
    text = f"## Goal\n\n{'x' * (MAX_SECTION_CHARS + 1)}\n"
    assert plan_excerpt(text)["goal"].endswith("[cut; read the plan file]")


def test_every_lifecycle_skill_starts_with_the_brief() -> None:
    from issue_flow import templating

    skills = Path(templating.__file__).parent / "templates" / "skills"
    stems = [s for s in templating.DEFAULT_SKILL_DIRS if s.startswith("iflow_")]
    for stem in stems:
        text = (skills / stem / "SKILL.md.j2").read_text(encoding="utf-8")
        assert '{% include "skills/_start.md.j2" %}' in text, stem
