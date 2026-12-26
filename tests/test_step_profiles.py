"""Per-step overrides in ``[issueflow.step_profiles]``."""

from __future__ import annotations

from pathlib import Path

import pytest

from issue_flow.step_profiles import (
    StepProfile,
    enrich_render_context,
    resolve_all,
    skill_stem_for_template,
)


def _write_config(tmp_path: Path, body: str) -> Path:
    cfg = tmp_path / "config.toml"
    cfg.write_text(f"[issueflow.step_profiles]\n{body}\n", encoding="utf-8")
    return cfg


def test_no_overrides_by_default(tmp_path: Path) -> None:
    assert resolve_all(tmp_path / "missing.toml") == {}


def test_level_and_table_forms(tmp_path: Path) -> None:
    cfg = _write_config(
        tmp_path,
        # A retired stem (``iflow_init``) maps to its merged skill.
        'iflow_init = "lean"\n'
        'iflow_build = { guidance = "guided", model = "opus", effort = "high" }\n'
        'iflow_close = "economy"',
    )
    assert resolve_all(cfg) == {
        "iflow_setup": StepProfile(guidance="lean"),
        "iflow_build": StepProfile("guided", "opus", "high"),
    }


@pytest.mark.parametrize(
    "body",
    [
        'iflow_build = "loose"',
        'iflow_build = { effort = "extreme" }',
        'iflow_build = { model = "a\\nb: c" }',
        'iflow_build = { speed = "fast" }',
        'nonsense = "lean"',
    ],
)
def test_bad_overrides_are_errors(tmp_path: Path, body: str) -> None:
    with pytest.raises(ValueError):
        resolve_all(_write_config(tmp_path, body))


def test_skill_stem_for_template() -> None:
    assert skill_stem_for_template("skills/iflow_plan/SKILL.md.j2") == "iflow_plan"
    assert skill_stem_for_template("skills/iflow_close/ci.md.j2") == "iflow_close"
    assert skill_stem_for_template("commands/iflow.md.j2") == "iflow_iflow"
    assert skill_stem_for_template("skills/caveman/SKILL.md.j2") is None
    assert skill_stem_for_template("skills/_start.md.j2") is None


def test_only_claude_gets_model_and_effort() -> None:
    base = {
        "guidance": "guided",
        "step_profiles": {"iflow_plan": StepProfile("lean", "opus", "high")},
    }
    template = "skills/iflow_plan/SKILL.md.j2"
    claude = enrich_render_context({**base, "editor": "claude"}, template)
    cursor = enrich_render_context({**base, "editor": "cursor"}, template)
    assert claude["skill_frontmatter"] == {"model": "opus", "effort": "high"}
    assert "skill_frontmatter" not in cursor
    assert cursor["guidance"] == "lean"
    other = enrich_render_context(
        {**base, "editor": "claude"}, "skills/iflow_run/x.md.j2"
    )
    assert other["guidance"] == "guided"
