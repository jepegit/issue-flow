"""``guidance = lean | guided``: the setting, its commands, and what it renders.

Both levels must keep the same commands, checks, and merge rules; only the amount
of instruction differs.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest
from typer.testing import CliRunner

from issue_flow.cli import app
from issue_flow.config import Settings
from issue_flow.editors import EDITORS
from issue_flow.init import run_init, run_update
from issue_flow.templating import render_template

LEVELS = ("lean", "guided")
# Every file an agent reads to take one issue without comments from pick to close.
LIFECYCLE = (
    "rules/AGENTS.md.j2",
    "skills/iflow_pick/SKILL.md.j2",
    "skills/iflow_pick/capture.md.j2",
    "skills/iflow_plan/SKILL.md.j2",
    "skills/iflow_build/SKILL.md.j2",
    "skills/iflow_close/SKILL.md.j2",
    "skills/iflow_close/changelog.md.j2",
)
LIFECYCLE_BUDGET = {"lean": 3000, "guided": 5000}
GUIDED_FILE_BUDGET = 900
RISKS = "a public interface or data format change, a new dependency, a deletion"


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ISSUEFLOW_GUIDANCE", raising=False)
    monkeypatch.delenv("ISSUEFLOW_CAPABLE_MODEL", raising=False)


def _config(tmp_path: Path, body: str) -> Path:
    path = tmp_path / ".issueflows" / "config.toml"
    path.parent.mkdir(exist_ok=True)
    path.write_text(f"[issueflow]\n{body}\n", encoding="utf-8")
    return path


def _render(tmp_path: Path, level: str) -> dict[str, str]:
    context = Settings().template_context(tmp_path, EDITORS["cursor"])
    return {
        name: render_template(name, {**context, "guidance": level})
        for name in LIFECYCLE
    }


def test_resolution_order(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings()
    assert settings.resolve_guidance(tmp_path) == "guided"
    monkeypatch.setenv("ISSUEFLOW_CAPABLE_MODEL", "true")
    assert settings.resolve_guidance(tmp_path) == "lean"
    monkeypatch.setenv("ISSUEFLOW_GUIDANCE", "guided")
    assert settings.resolve_guidance(tmp_path) == "guided"
    _config(tmp_path, "capable_model = true")
    assert settings.resolve_guidance(tmp_path) == "lean"
    _config(tmp_path, 'capable_model = true\nguidance = "guided"')
    assert settings.resolve_guidance(tmp_path) == "guided"


@pytest.mark.parametrize("level", LEVELS)
def test_word_budget_for_one_issue(tmp_path: Path, level: str) -> None:
    words = {name: len(text.split()) for name, text in _render(tmp_path, level).items()}
    assert sum(words.values()) <= LIFECYCLE_BUDGET[level], words
    if level == "guided":
        assert max(words.values()) <= GUIDED_FILE_BUDGET, words


def test_both_levels_keep_the_same_checks(tmp_path: Path) -> None:
    lean, guided = (_render(tmp_path, level) for level in LEVELS)
    pattern = re.compile(r"issue-flow agent [a-z-]+")
    for name in LIFECYCLE[1:]:
        assert set(pattern.findall(lean[name])) == set(pattern.findall(guided[name])), (
            name
        )
    for level in (lean, guided):
        close = level["skills/iflow_close/SKILL.md.j2"]
        assert "issue-flow agent verify --check --json" in close
        assert "Never `gh pr merge --admin`" in close
        for step in ("plan", "build"):
            assert RISKS in level[f"skills/iflow_{step}/SKILL.md.j2"]


def test_plan_stops_always_or_only_when_needed(tmp_path: Path) -> None:
    lean, guided = (
        _render(tmp_path, level)["skills/iflow_plan/SKILL.md.j2"] for level in LEVELS
    )
    assert "An open question, or a risky change" in lean
    assert "Only a confirmed hands-off run skips this stop" in guided
    assert "Check: the command to run and the result to expect" in guided


def test_missing_cli_continues_when_lean_and_stops_when_guided(tmp_path: Path) -> None:
    lean, guided = (
        _render(tmp_path, level)["skills/iflow_build/SKILL.md.j2"] for level in LEVELS
    )
    assert "say so in one line and use `git` and `gh`" in lean
    assert "`uv tool install issue-flow`" in guided


def test_command_saves_the_level_and_renders(tmp_path: Path) -> None:
    runner = CliRunner()
    args = ["-C", str(tmp_path), "--skip-dep-check"]
    assert runner.invoke(app, ["guidance", "lean", *args]).exit_code == 0
    build = tmp_path / ".cursor/skills/iflow-build/SKILL.md"
    assert "## Evidence" in build.read_text(encoding="utf-8")
    shown = runner.invoke(app, ["guidance", "-C", str(tmp_path)])
    assert "guidance = lean" in shown.stdout
    assert runner.invoke(app, ["guidance", "brief", *args]).exit_code == 2


def test_command_renders_the_editors_the_project_uses(tmp_path: Path) -> None:
    run_init(tmp_path, editors=["claude"])
    args = ["-C", str(tmp_path), "--skip-dep-check"]
    assert CliRunner().invoke(app, ["guidance", "lean", *args]).exit_code == 0
    build = tmp_path / ".claude/skills/iflow-build/SKILL.md"
    assert "## Evidence" in build.read_text(encoding="utf-8")
    assert not (tmp_path / ".cursor").exists()


def test_prep_is_an_alias(tmp_path: Path) -> None:
    runner = CliRunner()
    args = ["-C", str(tmp_path), "--skip-dep-check"]
    cfg = tmp_path / ".issueflows" / "config.toml"
    assert runner.invoke(app, ["prep", "fable", "--yes", *args]).exit_code == 0
    section = tomllib.loads(cfg.read_text(encoding="utf-8"))["issueflow"]
    assert (section["guidance"], section["caveman_default"]) == ("lean", False)
    assert runner.invoke(app, ["prep", "off", *args]).exit_code == 0
    section = tomllib.loads(cfg.read_text(encoding="utf-8"))["issueflow"]
    assert (section["guidance"], section["caveman_default"]) == ("guided", False)


def test_update_migrates_the_0_8_0_model_settings(tmp_path: Path) -> None:
    cfg = _config(
        tmp_path,
        '# mine\nmode = "standard"\n'
        "# Bake MODEL & EXECUTION DIRECTIVE sections into lifecycle skills.\n"
        "step_directives = true\n"
        "# When true, rendered skills follow the Claude Fable 5.2 prompting posture\n"
        "capable_model = true\n\n"
        "[issueflow.step_profiles]\n"
        'iflow_close = "economy"\niflow_plan = "reasoning"',
    )
    run_update(tmp_path, editors=["cursor"])
    text = cfg.read_text(encoding="utf-8")
    section = tomllib.loads(text)["issueflow"]
    assert section["guidance"] == "lean"
    assert not {"capable_model", "step_directives", "step_profiles"} & set(section)
    assert "# mine" in text
    assert "DIRECTIVE" not in text and "Fable" not in text


def test_step_override_reaches_claude_frontmatter(tmp_path: Path) -> None:
    _config(
        tmp_path,
        "[issueflow.step_profiles]\n"
        'iflow_close = { guidance = "lean", model = "haiku", effort = "low" }',
    )
    run_init(tmp_path, editors=["claude", "cursor"])
    skills = "skills/iflow-close/SKILL.md"
    claude = (tmp_path / ".claude" / skills).read_text(encoding="utf-8")
    cursor = (tmp_path / ".cursor" / skills).read_text(encoding="utf-8")
    head = claude.split("\n---\n")[0]
    assert "model: haiku" in head and "effort: low" in head
    assert "model: haiku" not in cursor
    assert "Leave a change that is outside this issue unstaged" in claude


def test_update_keeps_table_step_profiles(tmp_path: Path) -> None:
    path = _config(
        tmp_path,
        "[issueflow.step_profiles]\n"
        'iflow_build = { guidance = "guided", model = "opus" }\n'
        'iflow_plan = "reasoning"',
    )
    run_update(tmp_path, skip_dep_check=True)
    profiles = tomllib.loads(path.read_text(encoding="utf-8"))["issueflow"][
        "step_profiles"
    ]
    assert profiles == {"iflow_build": {"guidance": "guided", "model": "opus"}}


def test_project_that_turned_capable_off_stays_guided(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ISSUEFLOW_CAPABLE_MODEL", "true")
    _config(tmp_path, "capable_model = false")
    assert Settings().resolve_guidance(tmp_path) == "guided"
    run_update(tmp_path, skip_dep_check=True)
    assert Settings().resolve_guidance(tmp_path) == "guided"


def test_new_config_keeps_the_old_environment_flag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ISSUEFLOW_CAPABLE_MODEL", "true")
    result = CliRunner().invoke(app, ["config", "add", "-C", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert Settings().resolve_guidance(tmp_path) == "lean"
