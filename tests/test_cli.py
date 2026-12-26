"""Tests for the `issue-flow` Typer CLI."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from issue_flow.cli import app
from issue_flow.config import Settings

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _plain(text: str) -> str:
    """Strip ANSI color/style codes so help text can be matched reliably.

    Rich colorizes ``--help`` output when it thinks it is talking to a
    terminal (as on CI), which splits literals like ``--editor`` across escape
    sequences. Stripping the codes makes the assertions environment-agnostic.
    """
    return _ANSI_RE.sub("", text)


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def test_cli_version_option(runner: CliRunner) -> None:
    """`issue-flow --version` must print the package version and exit 0."""
    from importlib.metadata import version

    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert version("issue-flow") in result.stdout


def test_cli_lists_graphify_command(runner: CliRunner) -> None:
    """`issue-flow --help` must mention the `graphify` command."""
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "graphify" in result.stdout


def test_cli_help_offers_shell_completion(runner: CliRunner) -> None:
    """Root --help advertises Typer's one-time completion install (#313)."""
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    help_text = _plain(result.stdout)
    assert "--install-completion" in help_text
    assert "--show-completion" in help_text


def test_subcommand_help_omits_install_completion(runner: CliRunner) -> None:
    """Nested Typer apps keep add_completion=False so help stays uncluttered."""
    result = runner.invoke(app, ["agent", "--help"])
    assert result.exit_code == 0
    assert "--install-completion" not in _plain(result.stdout)


def test_init_help_documents_editor_option(runner: CliRunner) -> None:
    """`issue-flow init --help` must advertise the --editor option."""
    result = runner.invoke(app, ["init", "--help"])
    assert result.exit_code == 0
    assert "--editor" in _plain(result.stdout)


def test_init_editor_codex_scaffolds_skills_only(
    runner: CliRunner, tmp_path: Path
) -> None:
    """`issue-flow init --editor codex` writes the codex tree without commands."""
    result = runner.invoke(app, ["init", str(tmp_path), "--editor", "codex"])

    assert result.exit_code == 0, result.output
    assert (tmp_path / ".codex" / "skills" / "iflow" / "SKILL.md").is_file()
    assert not (tmp_path / ".codex" / "commands").exists()
    assert (tmp_path / "AGENTS.md").is_file()


def test_init_unknown_editor_exits_with_code_2(
    runner: CliRunner, tmp_path: Path
) -> None:
    result = runner.invoke(app, ["init", str(tmp_path), "--editor", "nano"])
    assert result.exit_code == 2


def test_init_help_documents_mode_option(runner: CliRunner) -> None:
    """`issue-flow init --help` must advertise the --mode option."""
    result = runner.invoke(app, ["init", "--help"])
    assert result.exit_code == 0
    plain = _plain(result.stdout)
    assert "--mode" in plain
    assert "simple" in plain


def test_init_mode_simple_scaffolds_subset_and_persists(
    runner: CliRunner, tmp_path: Path
) -> None:
    """`issue-flow init --mode simple` installs the subset and records the mode."""
    result = runner.invoke(app, ["init", str(tmp_path), "--mode", "simple"])
    assert result.exit_code == 0, result.output

    skills = tmp_path / ".cursor" / "skills"
    assert (skills / "iflow-setup" / "SKILL.md").is_file()
    assert (skills / "iflow-plan" / "SKILL.md").is_file()
    # Excluded by simple mode.
    assert not (skills / "iflow-close").exists()
    assert not (skills / "iflow-run").exists()
    assert not (skills / "iflow-issue").exists()

    config = tmp_path / ".issueflows" / "config.toml"
    assert config.is_file()
    assert 'mode = "simple"' in config.read_text(encoding="utf-8")


def test_init_unknown_mode_exits_with_code_2(runner: CliRunner, tmp_path: Path) -> None:
    result = runner.invoke(app, ["init", str(tmp_path), "--mode", "bogus"])
    assert result.exit_code == 2
    assert not (tmp_path / ".cursor").exists()


def test_update_has_no_mode_option(runner: CliRunner) -> None:
    """`issue-flow update` must not expose a --mode flag (init-only)."""
    result = runner.invoke(app, ["update", "--help"])
    assert result.exit_code == 0
    plain = _plain(result.stdout)
    assert "--force" in plain
    assert "--mode" not in plain


def test_mode_prints_hands_off(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ISSUEFLOW_HANDS_OFF", raising=False)
    result = runner.invoke(app, ["mode", "-C", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "hands_off = false" in result.stdout


def test_mode_hands_off_yes_renders_skip_confirm(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import tomllib

    monkeypatch.delenv("ISSUEFLOW_HANDS_OFF", raising=False)
    result = runner.invoke(
        app,
        ["mode", "hands-off", "-C", str(tmp_path), "--yes", "--skip-dep-check"],
    )
    assert result.exit_code == 0, result.output
    cfg = tmp_path / ".issueflows" / "config.toml"
    data = tomllib.loads(cfg.read_text(encoding="utf-8"))
    assert data["issueflow"]["hands_off"] is True
    skill = (tmp_path / ".cursor" / "skills" / "iflow-run" / "drive.md").read_text(
        encoding="utf-8"
    )
    assert "No drive confirm" in skill
    assert "short description" in skill
    assert "records **accept**" in skill

    off = runner.invoke(
        app,
        ["mode", "standard", "-C", str(tmp_path), "--yes", "--skip-dep-check"],
    )
    assert off.exit_code == 0, off.output
    data = tomllib.loads(cfg.read_text(encoding="utf-8"))
    assert data["issueflow"]["hands_off"] is False
    skill = (tmp_path / ".cursor" / "skills" / "iflow-run" / "drive.md").read_text(
        encoding="utf-8"
    )
    assert "No drive confirm" not in skill
    assert "Require `<N>`" in skill
    assert "**Drive confirm**" in skill


def test_mode_hands_off_decline_does_not_write(
    runner: CliRunner, tmp_path: Path
) -> None:
    result = runner.invoke(
        app,
        ["mode", "hands-off", "-C", str(tmp_path), "--skip-dep-check"],
        input="n\n",
    )
    assert result.exit_code == 1
    assert not (tmp_path / ".issueflows" / "config.toml").exists()


def test_mode_unknown_target_exits_2(runner: CliRunner, tmp_path: Path) -> None:
    result = runner.invoke(app, ["mode", "bogus", "-C", str(tmp_path)])
    assert result.exit_code == 2
    assert not (tmp_path / ".issueflows" / "config.toml").exists()


def test_prep_prints_capable_model(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ISSUEFLOW_CAPABLE_MODEL", raising=False)
    result = runner.invoke(app, ["prep", "-C", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "capable_model = false" in result.stdout


def test_prep_fable_yes_renders_and_turns_caveman_off(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import tomllib

    monkeypatch.delenv("ISSUEFLOW_CAPABLE_MODEL", raising=False)
    monkeypatch.delenv("ISSUEFLOW_CAVEMAN_DEFAULT", raising=False)
    result = runner.invoke(
        app,
        ["prep", "fable", "-C", str(tmp_path), "--yes", "--skip-dep-check"],
    )
    assert result.exit_code == 0, result.output
    cfg = tmp_path / ".issueflows" / "config.toml"
    data = tomllib.loads(cfg.read_text(encoding="utf-8"))
    assert data["issueflow"]["capable_model"] is True
    assert data["issueflow"]["caveman_default"] is False
    rule = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "## Capable model" in rule
    assert "Never skip the plan confirmation" not in rule
    direct = (tmp_path / ".cursor" / "skills" / "iflow-run" / "direct.md").read_text(
        encoding="utf-8"
    )
    assert "Capable model section" in direct
    close = (tmp_path / ".cursor" / "skills" / "iflow-close" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "Leave that path unstaged" in close
    assert "Bookkeeping step" in close
    assert "token economy over deep reasoning" not in close

    off = runner.invoke(
        app,
        ["prep", "off", "-C", str(tmp_path), "--yes", "--skip-dep-check"],
    )
    assert off.exit_code == 0, off.output
    data = tomllib.loads(cfg.read_text(encoding="utf-8"))
    assert data["issueflow"]["capable_model"] is False
    assert data["issueflow"]["caveman_default"] is False
    rule = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "## Capable model" not in rule
    assert "Never skip the plan confirmation" in rule


def test_prep_fable_decline_does_not_write(runner: CliRunner, tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        ["prep", "fable", "-C", str(tmp_path), "--skip-dep-check"],
        input="n\n",
    )
    assert result.exit_code == 1
    assert not (tmp_path / ".issueflows" / "config.toml").exists()


def test_prep_unknown_target_exits_2(runner: CliRunner, tmp_path: Path) -> None:
    result = runner.invoke(app, ["prep", "opus", "-C", str(tmp_path)])
    assert result.exit_code == 2
    assert not (tmp_path / ".issueflows" / "config.toml").exists()


def test_graphify_help_describes_passthrough(runner: CliRunner) -> None:
    result = runner.invoke(app, ["graphify", "--help"])
    assert result.exit_code == 0
    assert "graphify" in result.stdout.lower()


def test_sync_help_documents_apply(runner: CliRunner) -> None:
    result = runner.invoke(app, ["sync", "--help"])
    assert result.exit_code == 0
    assert "--apply" in _plain(result.stdout)


def test_sync_json_dry_run(runner: CliRunner, tmp_path: Path) -> None:
    settings = Settings()
    current = tmp_path / settings.issueflows_dir / settings.current_issues_folder
    current.mkdir(parents=True)
    (current / "issue1_status.md").write_text("- [ ] Done\n", encoding="utf-8")
    result = runner.invoke(app, ["sync", str(tmp_path), "--json"])
    assert result.exit_code == 0, result.output
    assert '"dry_run": true' in result.stdout


def test_graphify_invokes_graphify_when_available(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`issue-flow graphify` should call subprocess.run with the graphify CLI."""
    from issue_flow import graphify as graphify_module

    monkeypatch.setattr(
        graphify_module.shutil, "which", lambda _cmd: "/usr/bin/graphify"
    )

    captured: dict[str, Any] = {}

    class _Result:
        returncode = 0

    def fake_run(cmd: list[str], **kwargs: Any) -> _Result:
        captured["cmd"] = cmd
        return _Result()

    monkeypatch.setattr(graphify_module.subprocess, "run", fake_run)

    result = runner.invoke(app, ["graphify", "-C", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert captured["cmd"][0] == "graphify"
    # Default subcommand must be injected since graphify requires one.
    # We default to ``update`` (AST-only, no LLM API key required) so
    # ``issue-flow graphify`` works on a fresh machine with no backend
    # configured.
    assert captured["cmd"][1] == "update"


def test_graphify_forwards_extra_args(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A leading subcommand and trailing flags must reach `graphify` verbatim."""
    from issue_flow import graphify as graphify_module

    monkeypatch.setattr(
        graphify_module.shutil, "which", lambda _cmd: "/usr/bin/graphify"
    )

    captured: dict[str, Any] = {}

    class _Result:
        returncode = 0

    def fake_run(cmd: list[str], **kwargs: Any) -> _Result:
        captured["cmd"] = cmd
        return _Result()

    monkeypatch.setattr(graphify_module.subprocess, "run", fake_run)

    # `cluster-only` is a real graphify build subcommand; `--no-viz` is
    # one of its real flags. Both must reach graphify verbatim, and the
    # project root must be injected after the subcommand.
    result = runner.invoke(
        app, ["graphify", "-C", str(tmp_path), "cluster-only", "--no-viz"]
    )

    assert result.exit_code == 0, result.output
    assert captured["cmd"] == [
        "graphify",
        "cluster-only",
        str(tmp_path),
        "--no-viz",
    ]


def test_graphify_exits_nonzero_when_graphify_missing(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When graphify is not installed, `issue-flow graphify` exits with the error code from run_build."""
    from issue_flow import graphify as graphify_module

    monkeypatch.setattr(graphify_module.shutil, "which", lambda _cmd: None)
    monkeypatch.setattr(graphify_module, "_candidate_install_locations", lambda: [])

    def fail_run(*_a: Any, **_kw: Any) -> Any:
        raise AssertionError(
            "subprocess.run must not be called when graphify is missing"
        )

    monkeypatch.setattr(graphify_module.subprocess, "run", fail_run)

    result = runner.invoke(app, ["graphify", "-C", str(tmp_path)])

    assert result.exit_code == 2
    assert "graphifyy" in result.output


def test_graphify_propagates_graphify_exit_code(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import graphify as graphify_module

    monkeypatch.setattr(
        graphify_module.shutil, "which", lambda _cmd: "/usr/bin/graphify"
    )

    class _Result:
        returncode = 7

    monkeypatch.setattr(graphify_module.subprocess, "run", lambda *a, **kw: _Result())

    result = runner.invoke(app, ["graphify", "-C", str(tmp_path)])

    assert result.exit_code == 7


# ---------------------------------------------------------------------------
# status + agent sub-app
# ---------------------------------------------------------------------------


def _seed_issue(
    tmp_path: Path,
    number: int,
    *,
    plan: bool = False,
    status: str | None = None,
    title: str = "Title",
) -> None:
    cur = tmp_path / ".issueflows" / "01-current-issues"
    cur.mkdir(parents=True, exist_ok=True)
    (cur / f"issue{number}_original.md").write_text(
        f"# Issue #{number}: {title}\n\nbody\n", encoding="utf-8"
    )
    if plan:
        (cur / f"issue{number}_plan.md").write_text("plan\n", encoding="utf-8")
    if status is not None:
        (cur / f"issue{number}_status.md").write_text(status, encoding="utf-8")


def _json(output: str) -> Any:
    return json.loads(_plain(output))


def test_cli_lists_status_and_agent(runner: CliRunner) -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    plain = _plain(result.stdout)
    assert "status" in plain
    assert "doctor" in plain
    assert "agent" in plain


def test_agent_help_lists_subcommands(runner: CliRunner) -> None:
    result = runner.invoke(app, ["agent", "--help"])
    assert result.exit_code == 0
    plain = _plain(result.stdout)
    for sub in (
        "state",
        "preflight",
        "switchback",
        "branches",
        "resolve",
        "sweep",
        "audit",
        "repair",
        "capture",
        "archive",
        "label-candidates",
        "label-apply",
        "sub-issue-add",
        "pr-ready",
        "verify",
    ):
        assert sub in plain


def test_status_help_documents_local_and_json(runner: CliRunner) -> None:
    result = runner.invoke(app, ["status", "--help"])
    assert result.exit_code == 0
    plain = _plain(result.stdout)
    assert "--local" in plain
    assert "--json" in plain


def test_agent_state_json_reports_stage(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: None)
    _seed_issue(tmp_path, 5, plan=True)

    result = runner.invoke(app, ["agent", "state", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["focus"] == 5
    assert payload["resolved_via"] == "single-group"
    assert payload["stage"] == "build"
    assert payload["next_command"] == "/iflow-build"
    assert payload["epic_hint"] is None
    assert payload["epic_session"] is None
    # #386: no rendered skills -> nothing to compare, no drift.
    assert payload["skills_version"] is None
    assert payload["version_drift"] is False


def _stamp_iflow_skill(root: Path, version: str) -> None:
    skill = root / ".cursor" / "skills" / "iflow" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text(
        f"---\nname: iflow\nissue-flow-version: {version}\n---\n# iflow\n",
        encoding="utf-8",
    )


def test_agent_state_reports_version_drift(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """#386: skills stamped by an older CLI are flagged so /iflow can warn."""
    from issue_flow import __version__
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: None)
    _seed_issue(tmp_path, 5, plan=True)
    _stamp_iflow_skill(tmp_path, "0.4.2a4")

    result = runner.invoke(app, ["agent", "state", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["cli_version"] == __version__
    assert payload["skills_version"] == "0.4.2a4"
    assert payload["version_drift"] is True

    text = runner.invoke(app, ["agent", "state", "-C", str(tmp_path)])
    assert "issue-flow update" in text.output


def test_agent_state_no_drift_when_stamps_match(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import __version__
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: None)
    _seed_issue(tmp_path, 5, plan=True)
    _stamp_iflow_skill(tmp_path, __version__)

    result = runner.invoke(app, ["agent", "state", "-C", str(tmp_path), "--json"])

    payload = _json(result.stdout)
    assert payload["skills_version"] == __version__
    assert payload["version_drift"] is False


def test_agent_state_epic_hint_when_no_focus(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #210: no focus → epic_hint lists next_candidates; no auto-init."""
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: None)
    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: None)
    states = {11: "closed", 12: "open"}
    monkeypatch.setattr(
        gitutils_module,
        "gh_issue_state",
        lambda number, _cwd, _repo=None: states.get(number),
    )
    _seed_epic_plan(tmp_path)
    (tmp_path / ".issueflows" / "01-current-issues").mkdir(parents=True, exist_ok=True)

    result = runner.invoke(app, ["agent", "state", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["focus"] is None
    assert payload["next_command"] is None
    assert payload["epic_hint"] is not None
    epics = payload["epic_hint"]["epics"]
    assert len(epics) == 1
    assert epics[0]["epic"] == 9
    assert epics[0]["stage"] == 1
    assert epics[0]["next_candidates"] == [12]
    assert payload["epic_session"] is None


def test_agent_state_epic_session_when_no_focus(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #333: no focus + session file → epic_session set; epic_hint stays."""
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: None)
    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: None)
    states = {11: "closed", 12: "open"}
    monkeypatch.setattr(
        gitutils_module,
        "gh_issue_state",
        lambda number, _cwd, _repo=None: states.get(number),
    )
    _seed_epic_plan(tmp_path)
    current = tmp_path / ".issueflows" / "01-current-issues"
    current.mkdir(parents=True, exist_ok=True)
    (current / "epic_session.md").write_text(
        "epic: 9\nmode: one-and-ask\n", encoding="utf-8"
    )

    result = runner.invoke(app, ["agent", "state", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["focus"] is None
    assert payload["next_command"] is None
    assert payload["epic_session"] == {"epic": 9, "mode": "one-and-ask"}
    epics = payload["epic_hint"]["epics"]
    assert len(epics) == 1
    assert epics[0]["next_candidates"] == [12]


def test_agent_state_invalid_epic_session_is_null(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Unknown session mode is treated as missing (do not guess)."""
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: None)
    current = tmp_path / ".issueflows" / "01-current-issues"
    current.mkdir(parents=True)
    (current / "epic_session.md").write_text(
        "epic: 9\nmode: manual\n", encoding="utf-8"
    )

    result = runner.invoke(app, ["agent", "state", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["epic_session"] is None


def test_agent_state_no_epic_hint_falls_back_to_init(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: None)
    (tmp_path / ".issueflows" / "01-current-issues").mkdir(parents=True)

    result = runner.invoke(app, ["agent", "state", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["focus"] is None
    assert payload["epic_hint"] == {"epics": []}
    assert payload["epic_session"] is None
    assert payload["next_command"] == "/iflow-pick"


def test_agent_sweep_dry_run_does_not_move(runner: CliRunner, tmp_path: Path) -> None:
    _seed_issue(tmp_path, 1, status="- [x] Done\n")
    _seed_issue(tmp_path, 2, status="- [ ] Done\n")

    result = runner.invoke(
        app,
        ["agent", "sweep", "-C", str(tmp_path), "--except", "2", "--dry-run", "--json"],
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["dry_run"] is True
    moves = {m["issue"]: m for m in payload["moves"]}
    assert set(moves) == {1}
    assert moves[1]["to"] == "03-solved-issues"
    # Dry run: nothing actually moved.
    assert (
        tmp_path / ".issueflows" / "01-current-issues" / "issue1_original.md"
    ).exists()


def test_agent_sweep_applies_moves(runner: CliRunner, tmp_path: Path) -> None:
    _seed_issue(tmp_path, 1, status="- [x] Done\n")
    _seed_issue(tmp_path, 9)  # focus, kept

    result = runner.invoke(
        app, ["agent", "sweep", "-C", str(tmp_path), "--except", "9"]
    )

    assert result.exit_code == 0, result.output
    cur = tmp_path / ".issueflows" / "01-current-issues"
    solved = tmp_path / ".issueflows" / "03-solved-issues"
    assert not (cur / "issue1_original.md").exists()
    assert (solved / "issue1_original.md").exists()
    assert (cur / "issue9_original.md").exists()


def test_agent_sweep_accepts_project_dir_option(
    runner: CliRunner, tmp_path: Path
) -> None:
    """Regression #211: skills pass -C; sweep must not reject it."""
    help_result = runner.invoke(app, ["agent", "sweep", "--help"])
    assert help_result.exit_code == 0
    plain = _plain(help_result.stdout)
    assert "--project-dir" in plain
    assert "-C" in plain

    _seed_issue(tmp_path, 3)
    result = runner.invoke(
        app,
        ["agent", "sweep", "--except", "3", "-C", str(tmp_path), "--dry-run", "--json"],
    )
    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["except"] == 3
    assert payload["moves"] == []


def test_doctor_json_clean(runner: CliRunner, tmp_path: Path) -> None:
    _seed_issue(tmp_path, 5)
    for name in (
        "00-tools",
        "02-partly-solved-issues",
        "03-solved-issues",
        "04-designs-and-guides",
        "05-epics",
    ):
        (tmp_path / ".issueflows" / name).mkdir(parents=True, exist_ok=True)

    result = runner.invoke(app, ["doctor", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["findings"] == []


def test_doctor_reports_multi_focus_exit_code(
    runner: CliRunner, tmp_path: Path
) -> None:
    _seed_issue(tmp_path, 1)
    _seed_issue(tmp_path, 2)
    for name in (
        "00-tools",
        "02-partly-solved-issues",
        "03-solved-issues",
        "04-designs-and-guides",
        "05-epics",
    ):
        (tmp_path / ".issueflows" / name).mkdir(parents=True, exist_ok=True)

    result = runner.invoke(app, ["doctor", str(tmp_path), "--json"])

    assert result.exit_code == 1, result.output
    codes = {f["code"] for f in _json(result.stdout)["findings"]}
    assert "multi_focus" in codes


def test_doctor_fix_dry_run_does_not_move(runner: CliRunner, tmp_path: Path) -> None:
    _seed_issue(tmp_path, 1)
    _seed_issue(tmp_path, 2)
    for name in (
        "00-tools",
        "02-partly-solved-issues",
        "03-solved-issues",
        "04-designs-and-guides",
        "05-epics",
    ):
        (tmp_path / ".issueflows" / name).mkdir(parents=True, exist_ok=True)

    result = runner.invoke(
        app,
        ["doctor", str(tmp_path), "--fix", "--except", "2", "--dry-run", "--json"],
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["dry_run"] is True
    assert payload["moves"]
    cur = tmp_path / ".issueflows" / "01-current-issues"
    assert (cur / "issue1_original.md").exists()


def test_doctor_fix_refuses_ambiguous_focus(runner: CliRunner, tmp_path: Path) -> None:
    _seed_issue(tmp_path, 1)
    _seed_issue(tmp_path, 2)
    for name in (
        "00-tools",
        "02-partly-solved-issues",
        "03-solved-issues",
        "04-designs-and-guides",
        "05-epics",
    ):
        (tmp_path / ".issueflows" / name).mkdir(parents=True, exist_ok=True)

    result = runner.invoke(app, ["doctor", str(tmp_path), "--fix", "--json"])

    assert result.exit_code == 1, result.output
    assert "ambiguous" in _json(result.stdout)["error"]


def _seed_clean_tree(tmp_path: Path, number: int = 5) -> None:
    """Seed a single focus issue plus every expected ``.issueflows/`` subdir."""
    _seed_issue(tmp_path, number)
    for name in (
        "00-tools",
        "02-partly-solved-issues",
        "03-solved-issues",
        "04-designs-and-guides",
        "05-epics",
    ):
        (tmp_path / ".issueflows" / name).mkdir(parents=True, exist_ok=True)


def test_doctor_flags_editor_dir_without_scaffold(
    runner: CliRunner, tmp_path: Path
) -> None:
    _seed_clean_tree(tmp_path)
    # Claude Code in use (writes its own settings file) but never scaffolded.
    claude = tmp_path / ".claude"
    claude.mkdir()
    (claude / "settings.local.json").write_text("{}\n", encoding="utf-8")

    result = runner.invoke(app, ["doctor", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output  # INFO nudge, not an error
    findings = _json(result.stdout)["findings"]
    scaffold = [f for f in findings if f["code"] == "missing_editor_scaffold"]
    assert len(scaffold) == 1
    assert scaffold[0]["severity"] == "info"
    assert scaffold[0]["suggested_command"] == "issue-flow update --editor claude"


def test_doctor_skips_scaffolded_editor_dir(runner: CliRunner, tmp_path: Path) -> None:
    _seed_clean_tree(tmp_path)
    marker = tmp_path / ".claude" / "skills" / "iflow-setup" / "SKILL.md"
    marker.parent.mkdir(parents=True)
    marker.write_text(
        "---\nname: iflow-setup\ndescription: Scaffolded.\n---\n", encoding="utf-8"
    )

    result = runner.invoke(app, ["doctor", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    codes = {f["code"] for f in _json(result.stdout)["findings"]}
    assert "missing_editor_scaffold" not in codes


def test_doctor_ignores_absent_editor_dirs(runner: CliRunner, tmp_path: Path) -> None:
    _seed_clean_tree(tmp_path)  # no editor dirs at all

    result = runner.invoke(app, ["doctor", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    codes = {f["code"] for f in _json(result.stdout)["findings"]}
    assert "missing_editor_scaffold" not in codes


def test_doctor_reports_unmanaged_editor_skill(
    runner: CliRunner, tmp_path: Path
) -> None:
    _seed_clean_tree(tmp_path)
    skills = tmp_path / ".cursor" / "skills"
    for name in ("iflow-setup", "iflow-plan", "unslop"):
        folder = skills / name
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Packaged.\n---\n", encoding="utf-8"
        )
    extra = skills / "my-notes"
    extra.mkdir()
    (extra / "notes.md").write_text("mine\n", encoding="utf-8")
    (skills / "loose.md").write_text("file\n", encoding="utf-8")

    result = runner.invoke(app, ["doctor", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output  # INFO, not an error
    unmanaged = [
        f
        for f in _json(result.stdout)["findings"]
        if f["code"] == "unmanaged_editor_skill"
    ]
    assert len(unmanaged) == 1
    assert unmanaged[0]["severity"] == "info"
    assert unmanaged[0]["repairable"] is False
    assert ".cursor/skills/my-notes" in unmanaged[0]["message"]
    assert extra.is_dir()
    assert (extra / "notes.md").read_text(encoding="utf-8") == "mine\n"


def test_doctor_fix_leaves_unmanaged_editor_skill(
    runner: CliRunner, tmp_path: Path
) -> None:
    _seed_clean_tree(tmp_path)
    extra = tmp_path / ".cursor" / "skills" / "my-notes"
    extra.mkdir(parents=True)
    (extra / "notes.md").write_text("mine\n", encoding="utf-8")

    result = runner.invoke(
        app, ["doctor", str(tmp_path), "--fix", "--except", "5", "--json"]
    )

    assert result.exit_code == 0, result.output
    assert extra.is_dir()
    assert (extra / "notes.md").read_text(encoding="utf-8") == "mine\n"


def test_agent_preflight_json_handles_missing_git(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "git_available", lambda: False)

    result = runner.invoke(app, ["agent", "preflight", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["git_available"] is False


def test_agent_preflight_json_reports_issueflows_only_dirty(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "git_available", lambda: True)
    monkeypatch.setattr(gitutils_module, "fetch_prune", lambda _cwd: True)
    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: "main")
    monkeypatch.setattr(gitutils_module, "default_branch", lambda _cwd: "main")
    monkeypatch.setattr(gitutils_module, "working_tree_clean", lambda _cwd: False)
    monkeypatch.setattr(
        gitutils_module,
        "dirty_paths",
        lambda _cwd: [".issueflows/03-solved-issues/issue1_original.md"],
    )
    monkeypatch.setattr(gitutils_module, "ahead_behind", lambda _cwd, _d: (0, 0))

    result = runner.invoke(app, ["agent", "preflight", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["clean"] is False
    assert payload["dirty_paths"] == [".issueflows/03-solved-issues/issue1_original.md"]
    assert payload["issueflows_only"] is True
    assert payload["version_drift"] is False


def test_agent_preflight_warns_on_version_drift(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """#386: preflight carries the same drift fields + a note as agent state."""
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "git_available", lambda: True)
    monkeypatch.setattr(gitutils_module, "fetch_prune", lambda _cwd: True)
    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: "main")
    monkeypatch.setattr(gitutils_module, "default_branch", lambda _cwd: "main")
    monkeypatch.setattr(gitutils_module, "working_tree_clean", lambda _cwd: True)
    monkeypatch.setattr(gitutils_module, "dirty_paths", lambda _cwd: [])
    monkeypatch.setattr(gitutils_module, "ahead_behind", lambda _cwd, _d: (0, 0))
    _stamp_iflow_skill(tmp_path, "0.4.2a4")

    result = runner.invoke(app, ["agent", "preflight", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["skills_version"] == "0.4.2a4"
    assert payload["version_drift"] is True
    assert any("issue-flow update" in note for note in payload["notes"])


def test_agent_preflight_json_issueflows_only_false_when_mixed(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "git_available", lambda: True)
    monkeypatch.setattr(gitutils_module, "fetch_prune", lambda _cwd: True)
    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: "main")
    monkeypatch.setattr(gitutils_module, "default_branch", lambda _cwd: "main")
    monkeypatch.setattr(gitutils_module, "working_tree_clean", lambda _cwd: False)
    monkeypatch.setattr(
        gitutils_module,
        "dirty_paths",
        lambda _cwd: [".issueflows/x.md", "src/wip.py"],
    )
    monkeypatch.setattr(gitutils_module, "ahead_behind", lambda _cwd, _d: (0, 0))

    result = runner.invoke(app, ["agent", "preflight", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["issueflows_only"] is False
    assert "src/wip.py" in payload["dirty_paths"]


def test_agent_branches_json_classifies_remotes(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "git_available", lambda: True)
    monkeypatch.setattr(gitutils_module, "gh_available", lambda: True)
    monkeypatch.setattr(gitutils_module, "fetch_prune", lambda _cwd: True)
    monkeypatch.setattr(gitutils_module, "default_branch", lambda _cwd: "main")
    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: "main")
    monkeypatch.setattr(
        gitutils_module, "remote_owner_repo", lambda _cwd: ("octo", "repo")
    )
    monkeypatch.setattr(
        gitutils_module,
        "list_origin_branches",
        lambda _cwd: ["main", "merged-feat", "wip", "protected-x"],
    )
    monkeypatch.setattr(
        gitutils_module,
        "branch_is_protected",
        lambda _cwd, name, _repo=None: name == "protected-x",
    )

    def _cherry(_cwd: Path, base_ref: str, target_ref: str) -> int | None:
        assert base_ref == "origin/main"
        return {"origin/merged-feat": 0, "origin/wip": 2}.get(target_ref)

    monkeypatch.setattr(gitutils_module, "cherry_unique_count", _cherry)
    monkeypatch.setattr(
        gitutils_module,
        "unique_commit_onelines",
        lambda _cwd, _b, _t, limit=20, no_merges=False: ["abc WIP commit"],
    )
    monkeypatch.setattr(
        gitutils_module, "unique_diff_shortstat", lambda _cwd, _b, _t: " 1 file changed"
    )

    def _prs(_cwd: Path, head: str, _repo: str | None = None, limit: int = 20):
        if head == "wip":
            return [
                {
                    "number": 9,
                    "title": "WIP",
                    "state": "OPEN",
                    "url": "https://example/9",
                    "mergedAt": None,
                }
            ]
        if head == "merged-feat":
            return [
                {
                    "number": 8,
                    "title": "Done",
                    "state": "MERGED",
                    "url": "https://example/8",
                    "mergedAt": "2026-01-01T00:00:00Z",
                }
            ]
        return []

    monkeypatch.setattr(gitutils_module, "gh_prs_for_head", _prs)

    result = runner.invoke(
        app, ["agent", "branches", "-C", str(tmp_path), "--json", "--no-fetch"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["repo"] == "octo/repo"
    assert payload["default_branch"] == "main"
    assert payload["fetched"] is False
    deletable_names = {item["name"] for item in payload["deletable"]}
    unique_names = {item["name"] for item in payload["unique_work"]}
    skipped_names = {item["name"] for item in payload["skipped"]}
    assert deletable_names == {"merged-feat"}
    assert unique_names == {"wip"}
    assert "main" in skipped_names
    assert "protected-x" in skipped_names


def test_agent_switchback_refuses_dirty_tree(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "git_available", lambda: True)
    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: "42-fix")
    monkeypatch.setattr(gitutils_module, "default_branch", lambda _cwd: "main")
    monkeypatch.setattr(
        gitutils_module, "dirty_paths", lambda _cwd: ["src/wip.py", "notes.md"]
    )

    def explode(*_a: object, **_kw: object) -> object:
        raise AssertionError("must not switch or pull while the tree is dirty")

    monkeypatch.setattr(gitutils_module, "switch_branch", explode)
    monkeypatch.setattr(gitutils_module, "pull_ff_only", explode)

    result = runner.invoke(app, ["agent", "switchback", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 1, result.output
    payload = _json(result.stdout)
    assert payload["switched"] is False
    assert payload["pulled"] is False
    assert payload["dirty_paths"] == ["src/wip.py", "notes.md"]
    assert any("dirty" in note for note in payload["notes"])


def test_agent_switchback_switches_and_pulls_when_clean(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    calls: list[str] = []
    monkeypatch.setattr(gitutils_module, "git_available", lambda: True)
    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: "42-fix")
    monkeypatch.setattr(gitutils_module, "default_branch", lambda _cwd: "main")
    monkeypatch.setattr(gitutils_module, "dirty_paths", lambda _cwd: [])
    monkeypatch.setattr(
        gitutils_module,
        "switch_branch",
        lambda _cwd, branch: (calls.append(f"switch {branch}"), (True, None))[1],
    )
    monkeypatch.setattr(
        gitutils_module,
        "pull_ff_only",
        lambda _cwd: (calls.append("pull"), (True, None))[1],
    )

    result = runner.invoke(app, ["agent", "switchback", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["previous_branch"] == "42-fix"
    assert payload["default_branch"] == "main"
    assert payload["switched"] is True
    assert payload["pulled"] is True
    assert calls == ["switch main", "pull"]


def test_agent_switchback_already_on_default_still_pulls(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "git_available", lambda: True)
    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: "main")
    monkeypatch.setattr(gitutils_module, "default_branch", lambda _cwd: "main")
    monkeypatch.setattr(gitutils_module, "dirty_paths", lambda _cwd: [])

    def explode(*_a: object, **_kw: object) -> object:
        raise AssertionError("must not switch when already on the default branch")

    monkeypatch.setattr(gitutils_module, "switch_branch", explode)
    monkeypatch.setattr(gitutils_module, "pull_ff_only", lambda _cwd: (True, None))

    result = runner.invoke(app, ["agent", "switchback", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["switched"] is False
    assert payload["pulled"] is True
    assert any("already on main" in note for note in payload["notes"])


def test_agent_switchback_skips_linked_worktree(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "git_available", lambda: True)
    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: "42-fix")
    monkeypatch.setattr(gitutils_module, "default_branch", lambda _cwd: "main")
    monkeypatch.setattr(gitutils_module, "dirty_paths", lambda _cwd: [])
    monkeypatch.setattr(gitutils_module, "is_linked_worktree", lambda _cwd: True)
    monkeypatch.setattr(
        gitutils_module, "worktree_home_path", lambda _cwd: tmp_path / "home"
    )

    def explode(*_a: object, **_kw: object) -> object:
        raise AssertionError("must not switch or pull inside a linked worktree")

    monkeypatch.setattr(gitutils_module, "switch_branch", explode)
    monkeypatch.setattr(gitutils_module, "pull_ff_only", explode)

    result = runner.invoke(app, ["agent", "switchback", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["in_worktree"] is True
    assert payload["switched"] is False
    assert payload["pulled"] is False
    assert any("worktree" in note for note in payload["notes"])


def test_agent_switchback_reports_ff_refusal(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "git_available", lambda: True)
    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: "42-fix")
    monkeypatch.setattr(gitutils_module, "default_branch", lambda _cwd: "main")
    monkeypatch.setattr(gitutils_module, "dirty_paths", lambda _cwd: [])
    monkeypatch.setattr(
        gitutils_module, "switch_branch", lambda _cwd, _branch: (True, None)
    )
    monkeypatch.setattr(
        gitutils_module,
        "pull_ff_only",
        lambda _cwd: (False, "fatal: Not possible to fast-forward"),
    )
    monkeypatch.setattr(
        gitutils_module,
        "classify_default_sync",
        lambda *_a, **_k: {
            "action": "tracking_pr",
            "class": "tracking",
            "ahead": 1,
            "behind": 1,
            "commits": [],
            "tree_paths": [".issueflows/note.md"],
            "never": list(gitutils_module.DEFAULT_SYNC_NEVER),
        },
    )

    result = runner.invoke(app, ["agent", "switchback", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 1, result.output
    payload = _json(result.stdout)
    assert payload["switched"] is True
    assert payload["pulled"] is False
    assert payload["default_sync"]["action"] == "tracking_pr"
    assert any("fast-forward" in note for note in payload["notes"])
    assert any("tracking_pr" in note for note in payload["notes"])


def test_agent_switchback_missing_git_exits_nonzero(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "git_available", lambda: False)

    result = runner.invoke(app, ["agent", "switchback", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 1, result.output
    payload = _json(result.stdout)
    assert payload["git_available"] is False


def _seed_solved_issue(tmp_path: Path, number: int, *, title: str = "Title") -> None:
    solved = tmp_path / ".issueflows" / "03-solved-issues"
    solved.mkdir(parents=True, exist_ok=True)
    (solved / f"issue{number}_original.md").write_text(
        f"# Issue #{number}: {title}\n\nbody\n", encoding="utf-8"
    )
    (solved / f"issue{number}_status.md").write_text("- [x] Done\n", encoding="utf-8")


def test_agent_archive_dry_run_does_not_delete(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "head_sha", lambda _cwd: "abc123")
    _seed_solved_issue(tmp_path, 1, title="Old one")

    result = runner.invoke(
        app, ["agent", "archive", "1", "-C", str(tmp_path), "--dry-run", "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["dry_run"] is True
    assert payload["head_sha"] == "abc123"
    assert payload["issues"][0]["issue"] == 1
    assert payload["issues"][0]["title"] == "Old one"
    assert payload["removed"] == []
    solved = tmp_path / ".issueflows" / "03-solved-issues"
    assert (solved / "issue1_original.md").exists()


def test_agent_archive_deletes_files(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "head_sha", lambda _cwd: "abc123")
    _seed_solved_issue(tmp_path, 1)
    _seed_solved_issue(tmp_path, 2)  # kept

    result = runner.invoke(
        app, ["agent", "archive", "1", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert sorted(payload["removed"]) == [
        "issue1_original.md",
        "issue1_status.md",
    ]
    solved = tmp_path / ".issueflows" / "03-solved-issues"
    assert not (solved / "issue1_original.md").exists()
    assert (solved / "issue2_original.md").exists()


def test_agent_archive_never_touches_sibling_folders(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Archiving issue N deletes only its files inside 03-solved-issues/.

    Pins the safety contract: sibling .issueflows/ folders survive untouched,
    even when they contain files whose names match the issue<N>_* pattern of
    the archived issue, and non-issue files inside the solved folder (the
    dated summary) survive too.
    """
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "head_sha", lambda _cwd: "abc123")
    _seed_solved_issue(tmp_path, 1)

    base = tmp_path / ".issueflows"
    tools = base / "00-tools"
    tools.mkdir(parents=True)
    (tools / "README.md").write_text("# Tool index\n", encoding="utf-8")
    # The nasty case: an issue-pattern filename in the wrong folder.
    (tools / "issue1_helper.py").write_text("print('keep me')\n", encoding="utf-8")
    designs = base / "04-designs-and-guides"
    designs.mkdir(parents=True)
    (designs / "issue1_design-notes.md").write_text("keep\n", encoding="utf-8")
    current = base / "01-current-issues"
    current.mkdir(parents=True)
    (current / "issue1_original.md").write_text("active copy\n", encoding="utf-8")
    solved = base / "03-solved-issues"
    summary = solved / "2026-07-10_archived_issues.md"
    summary.write_text("# Archived issues\n", encoding="utf-8")

    result = runner.invoke(
        app, ["agent", "archive", "1", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 0, result.output
    # The solved group itself is gone...
    assert not (solved / "issue1_original.md").exists()
    assert not (solved / "issue1_status.md").exists()
    # ...and everything else survived.
    assert (tools / "README.md").exists()
    assert (tools / "issue1_helper.py").exists()
    assert (designs / "issue1_design-notes.md").exists()
    assert (current / "issue1_original.md").exists()
    assert summary.exists()


def test_agent_archive_refuses_missing_issue(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "head_sha", lambda _cwd: "abc123")
    _seed_solved_issue(tmp_path, 1)

    result = runner.invoke(
        app, ["agent", "archive", "1", "99", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["archived"] is False
    assert payload["missing"] == [99]
    # Nothing was deleted, not even the issue that does exist.
    solved = tmp_path / ".issueflows" / "03-solved-issues"
    assert (solved / "issue1_original.md").exists()


def test_agent_capture_errors_without_gh(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "gh_available", lambda: False)

    result = runner.invoke(
        app, ["agent", "capture", "5", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["written"] is False


def test_agent_capture_writes_original(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "gh_available", lambda: True)
    monkeypatch.setattr(
        gitutils_module, "remote_owner_repo", lambda _cwd: ("octo", "repo")
    )
    monkeypatch.setattr(
        gitutils_module,
        "gh_issue_view",
        lambda *_a, **_kw: {
            "number": 12,
            "title": "Fix the thing",
            "url": "https://github.com/octo/repo/issues/12",
            "body": "Please fix it.",
            "comments": [],
        },
    )

    result = runner.invoke(
        app, ["agent", "capture", "12", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["written"] is True
    assert payload["repo"] == "octo/repo"
    target = tmp_path / ".issueflows" / "01-current-issues" / "issue12_original.md"
    assert target.is_file()
    content = target.read_text(encoding="utf-8")
    assert "# Issue #12: Fix the thing" in content
    assert "Please fix it." in content


def test_agent_resolve_json(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    workspace = tmp_path / "workspace"
    repo = workspace / "alpha"
    sibling = workspace / "beta"
    repo.mkdir(parents=True)
    sibling.mkdir()
    (repo / ".issueflows" / "01-current-issues").mkdir(parents=True)
    (sibling / ".issueflows").mkdir()

    monkeypatch.setattr(
        gitutils_module, "remote_owner_repo", lambda _cwd: ("octo", "repo")
    )
    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: "67-fix")
    monkeypatch.setattr(gitutils_module, "default_branch", lambda _cwd: "main")
    monkeypatch.setattr(gitutils_module, "git_available", lambda: True)

    nested = repo / "src" / "mod.py"
    nested.parent.mkdir(parents=True)
    nested.write_text("x", encoding="utf-8")

    result = runner.invoke(
        app,
        ["agent", "resolve", "-C", str(repo), "--from-file", str(nested), "--json"],
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["project_root"] == str(repo.resolve())
    assert payload["repo"] == "octo/repo"
    assert payload["branch"] == "67-fix"
    assert payload["default_branch"] == "main"
    assert payload["issueflows_dir"] == ".issueflows"
    assert payload["sibling_roots"] == [str(sibling.resolve())]


def test_agent_resolve_fails_without_scaffold(
    runner: CliRunner, tmp_path: Path
) -> None:
    result = runner.invoke(app, ["agent", "resolve", "-C", str(tmp_path), "--json"])
    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["project_root"] is None
    assert payload["workspace_root"] is None
    assert payload["resolved_via_workspace_default"] is False


# ---------------------------------------------------------------------------
# agent open-workspace (issue #253)
# ---------------------------------------------------------------------------


def test_agent_open_workspace_print_default_path(
    runner: CliRunner, tmp_path: Path
) -> None:
    (tmp_path / ".issueflows" / "01-current-issues").mkdir(parents=True)

    result = runner.invoke(
        app, ["agent", "open-workspace", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["path"] == str(tmp_path.resolve())
    assert payload["resolved_via"] == "project_dir"
    assert payload["opened"] is False
    assert payload["suggested_argv"]
    assert payload["suggested_argv"][-1] == str(tmp_path.resolve())


def test_agent_open_workspace_member_name(runner: CliRunner, tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    alpha = workspace / "alpha"
    beta = workspace / "beta"
    (alpha / ".issueflows").mkdir(parents=True)
    (beta / ".issueflows").mkdir(parents=True)
    (workspace / "issueflow-workspace.toml").write_text(
        '[workspace]\ndefault = "alpha"\nmembers = ["alpha", "beta"]\n',
        encoding="utf-8",
    )

    result = runner.invoke(
        app,
        ["agent", "open-workspace", "beta", "-C", str(alpha), "--json"],
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["path"] == str(beta.resolve())
    assert payload["resolved_via"] == "workspace_member"
    assert payload["opened"] is False


def test_agent_open_workspace_missing_target(runner: CliRunner, tmp_path: Path) -> None:
    (tmp_path / ".issueflows").mkdir()
    result = runner.invoke(
        app,
        [
            "agent",
            "open-workspace",
            "no-such-member",
            "-C",
            str(tmp_path),
            "--json",
        ],
    )
    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["path"] is None
    assert payload["error"]


def test_agent_open_workspace_open_without_binary(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / ".issueflows" / "01-current-issues").mkdir(parents=True)
    monkeypatch.setattr("issue_flow.agent.shutil.which", lambda _name: None)

    result = runner.invoke(
        app,
        ["agent", "open-workspace", "-C", str(tmp_path), "--open", "--json"],
    )

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["path"] == str(tmp_path.resolve())
    assert payload["opened"] is False
    assert payload["binary_found"] is False
    assert "no editor binary" in (payload["error"] or "")


def test_agent_open_workspace_open_launches(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / ".issueflows" / "01-current-issues").mkdir(parents=True)
    calls: list[list[str]] = []

    monkeypatch.setattr(
        "issue_flow.agent.shutil.which",
        lambda name: "/usr/bin/cursor" if name == "cursor" else None,
    )

    def _fake_popen(argv: list[str], **_kwargs: Any) -> object:
        calls.append(list(argv))
        return object()

    monkeypatch.setattr("issue_flow.agent.subprocess.Popen", _fake_popen)

    result = runner.invoke(
        app,
        ["agent", "open-workspace", "-C", str(tmp_path), "--open", "--json"],
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["opened"] is True
    assert payload["binary"] == "/usr/bin/cursor"
    assert calls == [["/usr/bin/cursor", str(tmp_path.resolve())]]


# ---------------------------------------------------------------------------
# agent worktree-add / list / remove (issue #255)
# ---------------------------------------------------------------------------


def _init_git_repo(path: Path, *, branch: str = "main") -> None:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["git", "init", "-b", branch],
        cwd=path,
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "config", "user.email", "t@example.com"],
        cwd=path,
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "tester"],
        cwd=path,
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "commit", "--allow-empty", "-m", "init"],
        cwd=path,
        check=True,
        capture_output=True,
        text=True,
    )


def test_agent_worktree_add_keeps_home_on_default(
    runner: CliRunner, tmp_path: Path
) -> None:
    home = tmp_path / "demo"
    _init_git_repo(home)

    result = runner.invoke(
        app,
        [
            "agent",
            "worktree-add",
            "12",
            "--slug",
            "fix-login",
            "-C",
            str(home),
            "--json",
        ],
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    expected = tmp_path / "demo-12"
    assert payload["path"] == str(expected.resolve())
    assert payload["branch"] == "12-fix-login"
    assert payload["created"] is True
    assert payload["home_branch"] == "main"
    home_branch = subprocess.run(
        ["git", "branch", "--show-current"],
        cwd=home,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert home_branch == "main"
    wt_branch = subprocess.run(
        ["git", "branch", "--show-current"],
        cwd=expected,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert wt_branch == "12-fix-login"


def test_agent_worktree_add_is_idempotent(runner: CliRunner, tmp_path: Path) -> None:
    home = tmp_path / "demo"
    _init_git_repo(home)
    args = [
        "agent",
        "worktree-add",
        "12",
        "--slug",
        "fix-login",
        "-C",
        str(home),
        "--json",
    ]
    first = runner.invoke(app, args)
    assert first.exit_code == 0, first.output
    second = runner.invoke(app, args)
    assert second.exit_code == 0, second.output
    payload = _json(second.stdout)
    assert payload["created"] is False
    assert payload["path"] == str((tmp_path / "demo-12").resolve())


def test_agent_worktree_remove_refuses_dirty(runner: CliRunner, tmp_path: Path) -> None:
    home = tmp_path / "demo"
    _init_git_repo(home)
    add = runner.invoke(
        app,
        [
            "agent",
            "worktree-add",
            "3",
            "--slug",
            "wip",
            "-C",
            str(home),
            "--json",
        ],
    )
    assert add.exit_code == 0, add.output
    wt = tmp_path / "demo-3"
    (wt / "dirty.txt").write_text("x", encoding="utf-8")

    result = runner.invoke(
        app,
        ["agent", "worktree-remove", "3", "-C", str(home), "--json"],
    )
    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["removed"] is False
    assert "dirty" in (payload["error"] or "")
    assert wt.is_dir()


def test_agent_worktree_remove_by_number(runner: CliRunner, tmp_path: Path) -> None:
    home = tmp_path / "demo"
    _init_git_repo(home)
    add = runner.invoke(
        app,
        ["agent", "worktree-add", "3", "--slug", "wip", "-C", str(home), "--json"],
    )
    assert add.exit_code == 0, add.output

    result = runner.invoke(
        app,
        ["agent", "worktree-remove", "3", "-C", str(home), "--json"],
    )
    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["removed"] is True
    assert not (tmp_path / "demo-3").exists()


def _git_cli(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )


def _repo_with_origin_cli(tmp_path: Path) -> Path:
    home = tmp_path / "demo"
    remote = tmp_path / "remote.git"
    home.mkdir()
    _git_cli(home, "init", "-b", "main")
    _git_cli(home, "config", "user.email", "t@example.com")
    _git_cli(home, "config", "user.name", "tester")
    _git_cli(home, "commit", "--allow-empty", "-m", "init")
    subprocess.run(
        ["git", "init", "--bare", str(remote)],
        check=True,
        capture_output=True,
        text=True,
    )
    _git_cli(home, "remote", "add", "origin", str(remote))
    _git_cli(home, "push", "-u", "origin", "main")
    _git_cli(home, "remote", "set-head", "origin", "main")
    return home


def test_agent_worktree_add_starts_from_origin_when_home_ahead(
    runner: CliRunner, tmp_path: Path
) -> None:
    home = _repo_with_origin_cli(tmp_path)
    origin_sha = subprocess.run(
        ["git", "rev-parse", "origin/main"],
        cwd=home,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    (home / ".issueflows").mkdir()
    (home / ".issueflows" / "note.md").write_text("local", encoding="utf-8")
    _git_cli(home, "add", ".issueflows/note.md")
    _git_cli(home, "commit", "-m", "local-ahead")
    home_sha = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=home,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert home_sha != origin_sha

    result = runner.invoke(
        app,
        [
            "agent",
            "worktree-add",
            "303",
            "--slug",
            "default-sync",
            "-C",
            str(home),
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    wt = tmp_path / "demo-303"
    wt_sha = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=wt,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert wt_sha == origin_sha
    home_branch = subprocess.run(
        ["git", "branch", "--show-current"],
        cwd=home,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert home_branch == "main"


def test_agent_default_sync_json(runner: CliRunner, tmp_path: Path) -> None:
    home = _repo_with_origin_cli(tmp_path)
    result = runner.invoke(app, ["agent", "default-sync", "-C", str(home), "--json"])
    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["action"] == "even"
    assert payload["ahead"] == 0
    assert "rebase default" in payload["never"]


# ---------------------------------------------------------------------------
# agent version-plan (issue #133)
# ---------------------------------------------------------------------------


def test_agent_version_plan_static_project(runner: CliRunner, tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "x"\nversion = "0.4.1a4"\n', encoding="utf-8"
    )

    result = runner.invoke(
        app, ["agent", "version-plan", "-C", str(tmp_path), "--bump", "beta", "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["strategy"] == "uv"
    assert payload["current_version"] == "0.4.1a4"
    assert payload["planned_version"] == "0.4.1b1"
    assert payload["planned_tag"] is None
    assert payload["commands"] == ["uv version --bump beta"]


def test_agent_version_plan_tag_project_defaults_to_channel(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "x"\ndynamic = ["version"]\n\n[tool.setuptools_scm]\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(gitutils_module, "latest_tag", lambda _cwd: "v1.0.4a2")

    result = runner.invoke(
        app, ["agent", "version-plan", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["strategy"] == "tag"
    assert payload["latest_tag"] == "v1.0.4a2"
    # No level given -> pre-release-aware default keeps the alpha channel.
    assert payload["levels"] == ["alpha"]
    assert payload["planned_tag"] == "v1.0.4a3"
    assert payload["commands"][0] == "git tag v1.0.4a3"
    assert any("after the PR merges" in note for note in payload["notes"])


def test_agent_version_plan_tag_project_without_tags_fails(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "x"\ndynamic = ["version"]\n\n[tool.setuptools_scm]\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(gitutils_module, "latest_tag", lambda _cwd: None)

    result = runner.invoke(
        app, ["agent", "version-plan", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["planned_tag"] is None
    assert any("no git tags" in note for note in payload["notes"])


def test_agent_version_plan_unknown_strategy_fails(
    runner: CliRunner, tmp_path: Path
) -> None:
    result = runner.invoke(
        app, ["agent", "version-plan", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["strategy"] == "unknown"
    assert payload["commands"] == []


def test_agent_version_plan_flags_filled_brief(
    runner: CliRunner, tmp_path: Path
) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "x"\nversion = "1.0.0"\n', encoding="utf-8"
    )
    designs = tmp_path / ".issueflows" / "04-designs-and-guides"
    designs.mkdir(parents=True)
    (designs / "this-project.md").write_text(
        "# x\n\n## Release & version bump\n\nWe tag manually on main.\n",
        encoding="utf-8",
    )

    result = runner.invoke(
        app, ["agent", "version-plan", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["brief_release_section"] == "filled"
    assert any("wins over" in note for note in payload["notes"])


# ---------------------------------------------------------------------------
# agent epic-status (issue #138)
# ---------------------------------------------------------------------------

_EPIC_PLAN = """# Epic #9: Test epic

Status: confirmed

## Stage 1 — first

### Issue: Done thing

- Spec: closed already.
- Depends on: none
- yolo: no
- Published: #11

### Issue: Open thing

- Spec: ready to work.
- Depends on: #11
- yolo: yes
- Published: #12

## Stage 2 — second

### Issue: Future thing

- Spec: not yet published.
- Depends on: #12
- yolo: no
"""


def _seed_epic_plan(tmp_path: Path) -> None:
    epics = tmp_path / ".issueflows" / "05-epics"
    epics.mkdir(parents=True)
    (epics / "epic9_plan.md").write_text(_EPIC_PLAN, encoding="utf-8")


def test_agent_epic_status_reports_stages_and_candidates(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    _seed_epic_plan(tmp_path)
    states = {11: "closed", 12: "open"}
    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: None)
    monkeypatch.setattr(
        gitutils_module,
        "gh_issue_state",
        lambda number, _cwd, _repo=None: states.get(number),
    )

    result = runner.invoke(
        app, ["agent", "epic-status", "9", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["epic"] == 9
    assert payload["plan_status"] == "confirmed"
    stage1, stage2 = payload["stages"]
    assert stage1["done"] is False  # #12 is still open
    assert stage1["issues"][0]["state"] == "closed"
    assert stage1["issues"][1]["state"] == "open"
    # #12's only dependency (#11) is closed -> unblocked candidate.
    assert stage1["issues"][1]["blocked_by"] == []
    assert payload["current_stage"] == 1
    assert payload["next_candidates"] == [12]
    # Stage 2's spec is unpublished and blocked by the open #12.
    assert stage2["issues"][0]["state"] == "unpublished"
    assert stage2["issues"][0]["blocked_by"] == [12]


def test_agent_epic_status_local_skips_github(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    _seed_epic_plan(tmp_path)

    def explode(*_a: object, **_kw: object) -> object:
        raise AssertionError("gh must not be queried with --local")

    monkeypatch.setattr(gitutils_module, "gh_issue_state", explode)
    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: None)

    result = runner.invoke(
        app, ["agent", "epic-status", "9", "-C", str(tmp_path), "--local", "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["local"] is True
    assert payload["stages"][0]["issues"][0]["state"] == "published"


def test_agent_epic_status_missing_plan_fails(
    runner: CliRunner, tmp_path: Path
) -> None:
    result = runner.invoke(
        app, ["agent", "epic-status", "9", "-C", str(tmp_path), "--json"]
    )
    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert "no epic plan" in payload["error"]


# ---------------------------------------------------------------------------
# agent queue helpers + label-candidates / label-apply (issues #140 / #174)
# ---------------------------------------------------------------------------


def _fake_meta(
    number: int,
    *,
    state: str = "OPEN",
    body: str = "",
    labels: list[str] | None = None,
) -> dict[str, object]:
    return {
        "number": number,
        "title": f"Issue {number}",
        "state": state,
        "body": body,
        "labels": [{"name": name} for name in (labels or [])],
    }


def test_label_candidates_json_shape(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    listing = [
        _fake_meta(1, labels=["yolo"]),
        _fake_meta(2, labels=["enhancement"]),
    ]
    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: ("o", "r"))
    monkeypatch.setattr(
        gitutils_module,
        "gh_issue_list_meta",
        lambda _cwd, _repo=None, label=None, limit=100: listing,
    )
    monkeypatch.setattr(
        gitutils_module, "gh_label_names", lambda _cwd, _repo=None: {"yolo", "bug"}
    )

    result = runner.invoke(
        app, ["agent", "label-candidates", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["kind"] == "yolo"
    assert payload["label"] == "yolo"
    assert payload["label_exists"] is True
    assert payload["repo"] == "o/r"
    by_number = {entry["number"]: entry for entry in payload["candidates"]}
    assert by_number[1]["has_label"] is True
    assert by_number[2]["has_label"] is False
    assert "enhancement" in by_number[2]["labels"]


def test_label_candidates_unknown_kind_fails(runner: CliRunner, tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        ["agent", "label-candidates", "-C", str(tmp_path), "--kind", "nope", "--json"],
    )
    assert result.exit_code == 2
    payload = _json(result.stdout)
    assert "unknown review kind" in payload["error"]


def test_label_apply_dry_run_does_not_call_edit(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    called: list[object] = []

    def boom(*_args: object, **_kwargs: object) -> tuple[bool, str | None]:
        called.append(True)
        return False, "should not be called"

    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: None)
    monkeypatch.setattr(gitutils_module, "gh_issue_edit", boom)

    result = runner.invoke(
        app,
        [
            "agent",
            "label-apply",
            "10",
            "11",
            "--label",
            "yolo",
            "--dry-run",
            "-C",
            str(tmp_path),
            "--json",
        ],
    )

    assert result.exit_code == 0, result.output
    assert called == []
    payload = _json(result.stdout)
    assert payload["dry_run"] is True
    assert [entry["number"] for entry in payload["results"]] == [10, 11]
    assert all(entry["ok"] and entry["dry_run"] for entry in payload["results"])


def test_label_apply_calls_gh_issue_edit(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    edits: list[tuple[int, list[str]]] = []

    def fake_edit(
        number: int,
        _cwd: Path,
        *,
        repo: str | None = None,
        add_labels: list[str] | None = None,
        remove_labels: list[str] | None = None,
        milestone: str | None = None,
    ) -> tuple[bool, str | None]:
        edits.append((number, list(add_labels or [])))
        return True, None

    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: ("o", "r"))
    monkeypatch.setattr(gitutils_module, "gh_issue_edit", fake_edit)

    result = runner.invoke(
        app,
        [
            "agent",
            "label-apply",
            "7",
            "--label",
            "fast-track",
            "-C",
            str(tmp_path),
            "--json",
        ],
    )

    assert result.exit_code == 0, result.output
    assert edits == [(7, ["fast-track"])]
    payload = _json(result.stdout)
    assert payload["label"] == "fast-track"
    assert payload["results"][0]["ok"] is True


def test_sub_issue_add_skips_already_linked(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    called: list[object] = []

    def boom(*_args: object, **_kwargs: object) -> tuple[bool, str | None]:
        called.append(True)
        return False, "should not be called"

    monkeypatch.setattr(gitutils_module, "gh_available", lambda: True)
    monkeypatch.setattr(
        gitutils_module, "remote_owner_repo", lambda _cwd: ("octo", "repo")
    )
    monkeypatch.setattr(
        gitutils_module, "gh_list_sub_issue_numbers", lambda *_a, **_k: [240]
    )
    monkeypatch.setattr(gitutils_module, "gh_add_sub_issue", boom)

    result = runner.invoke(
        app,
        [
            "agent",
            "sub-issue-add",
            "12",
            "240",
            "-C",
            str(tmp_path),
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    assert called == []
    payload = _json(result.stdout)
    assert payload["skipped"] is True
    assert payload["linked"] is False
    assert payload["parent"] == 12
    assert payload["child"] == 240


def test_sub_issue_add_dry_run_does_not_post(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    called: list[object] = []

    def boom(*_args: object, **_kwargs: object) -> tuple[bool, str | None]:
        called.append(True)
        return False, "should not be called"

    monkeypatch.setattr(gitutils_module, "gh_available", lambda: True)
    monkeypatch.setattr(
        gitutils_module, "remote_owner_repo", lambda _cwd: ("octo", "repo")
    )
    monkeypatch.setattr(
        gitutils_module, "gh_list_sub_issue_numbers", lambda *_a, **_k: []
    )
    monkeypatch.setattr(
        gitutils_module, "gh_issue_database_id", lambda *_a, **_k: 3000028010
    )
    monkeypatch.setattr(gitutils_module, "gh_add_sub_issue", boom)

    result = runner.invoke(
        app,
        [
            "agent",
            "sub-issue-add",
            "12",
            "240",
            "--dry-run",
            "-C",
            str(tmp_path),
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    assert called == []
    payload = _json(result.stdout)
    assert payload["dry_run"] is True
    assert payload["child_id"] == 3000028010
    assert payload["linked"] is False


def test_sub_issue_add_calls_gh_add(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    links: list[tuple[int, int]] = []

    def fake_add(
        parent: int,
        child_id: int,
        _cwd: Path,
        repo: str | None = None,
    ) -> tuple[bool, str | None]:
        links.append((parent, child_id))
        return True, None

    monkeypatch.setattr(gitutils_module, "gh_available", lambda: True)
    monkeypatch.setattr(
        gitutils_module, "remote_owner_repo", lambda _cwd: ("octo", "repo")
    )
    monkeypatch.setattr(
        gitutils_module, "gh_list_sub_issue_numbers", lambda *_a, **_k: []
    )
    monkeypatch.setattr(
        gitutils_module, "gh_issue_database_id", lambda *_a, **_k: 3000028010
    )
    monkeypatch.setattr(gitutils_module, "gh_add_sub_issue", fake_add)

    result = runner.invoke(
        app,
        [
            "agent",
            "sub-issue-add",
            "12",
            "240",
            "-C",
            str(tmp_path),
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    assert links == [(12, 3000028010)]
    payload = _json(result.stdout)
    assert payload["linked"] is True
    assert payload["child_id"] == 3000028010


def test_agent_queue_honours_configured_yolo_label(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    issueflows = tmp_path / ".issueflows"
    issueflows.mkdir()
    (issueflows / "config.toml").write_text(
        '[issueflow]\nyolo_label = "fast-track"\n', encoding="utf-8"
    )
    metas = {
        1: _fake_meta(1, labels=["fast-track"]),
        2: _fake_meta(2, labels=["yolo"]),
    }
    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: None)
    monkeypatch.setattr(
        gitutils_module,
        "gh_issue_meta",
        lambda number, _cwd, _repo=None: metas.get(number),
    )

    result = runner.invoke(
        app, ["agent", "queue", "1", "2", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    by_number = {entry["number"]: entry for entry in payload["queue"]}
    assert by_number[1]["yolo"] is True
    assert by_number[2]["yolo"] is False
    # #386: hands-off drivers read the non-yolo lane summary from the payload.
    assert payload["nonyolo"] == [2]
    assert payload["nonyolo_count"] == 1


# ---------------------------------------------------------------------------
# agent queue (issue #140)
# ---------------------------------------------------------------------------


def test_agent_queue_numbers_orders_by_dependencies(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    metas = {
        1: _fake_meta(1, labels=["yolo"]),
        2: _fake_meta(2, body="Depends on #1."),
        3: _fake_meta(3, state="CLOSED"),
    }
    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: None)
    monkeypatch.setattr(
        gitutils_module,
        "gh_issue_meta",
        lambda number, _cwd, _repo=None: metas.get(number),
    )

    result = runner.invoke(
        app, ["agent", "queue", "2", "1", "3", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert [entry["number"] for entry in payload["queue"]] == [1, 2]
    assert payload["queue"][0]["yolo"] is True
    assert payload["skipped_closed"] == [3]


def test_agent_queue_closed_dependency_outside_queue_is_satisfied(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # #364: deps outside the queue are looked up; closed ones do not block.
    from issue_flow import gitutils as gitutils_module

    metas = {
        346: _fake_meta(346, body="Depends on: #344"),
        347: _fake_meta(347, body="Depends on: #346"),
    }
    states = {344: "closed", 99: "open"}
    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: None)
    monkeypatch.setattr(
        gitutils_module,
        "gh_issue_meta",
        lambda number, _cwd, _repo=None: metas.get(number),
    )
    monkeypatch.setattr(
        gitutils_module,
        "gh_issue_state",
        lambda number, _cwd, _repo=None: states.get(number),
    )

    result = runner.invoke(
        app, ["agent", "queue", "347", "346", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert [entry["number"] for entry in payload["queue"]] == [346, 347]
    assert payload["blocked"] == []


def test_agent_queue_refuses_partial_fetch(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: None)
    monkeypatch.setattr(
        gitutils_module, "gh_issue_meta", lambda _n, _cwd, _repo=None: None
    )

    result = runner.invoke(app, ["agent", "queue", "1", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert "refusing" in payload["error"]


def test_agent_queue_reports_cycle(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    metas = {
        1: _fake_meta(1, body="Depends on #2."),
        2: _fake_meta(2, body="Depends on #1."),
    }
    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: None)
    monkeypatch.setattr(
        gitutils_module,
        "gh_issue_meta",
        lambda number, _cwd, _repo=None: metas.get(number),
    )

    result = runner.invoke(
        app, ["agent", "queue", "1", "2", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["cycle"] == [1, 2]


def test_agent_queue_requires_exactly_one_source(
    runner: CliRunner, tmp_path: Path
) -> None:
    result = runner.invoke(
        app,
        ["agent", "queue", "1", "--label", "x", "-C", str(tmp_path), "--json"],
    )
    assert result.exit_code == 2

    result = runner.invoke(app, ["agent", "queue", "-C", str(tmp_path), "--json"])
    assert result.exit_code == 2


def test_agent_queue_epic_source_uses_current_stage(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    _seed_epic_plan(tmp_path)  # epic 9: stage 1 has #11 (closed) and #12 (open)
    states = {11: "closed", 12: "open"}
    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: None)
    monkeypatch.setattr(
        gitutils_module,
        "gh_issue_state",
        lambda number, _cwd, _repo=None: states.get(number),
    )

    result = runner.invoke(
        app, ["agent", "queue", "--epic", "9", "-C", str(tmp_path), "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["source"] == {"type": "epic", "value": 9, "stage": 1}
    assert [entry["number"] for entry in payload["queue"]] == [12]
    assert payload["queue"][0]["yolo"] is True
    assert payload["skipped_closed"] == [11]


# ---------------------------------------------------------------------------
# workspace registry (issue #126)
# ---------------------------------------------------------------------------


def _seed_workspace(tmp_path: Path, *, default: str | None = "alpha") -> Path:
    """Workspace dir with two scaffolded members and a registry file."""
    workspace = tmp_path / "workspace"
    for name in ("alpha", "beta"):
        (workspace / name / ".issueflows" / "01-current-issues").mkdir(parents=True)
    lines = ["[workspace]"]
    if default is not None:
        lines.append(f'default = "{default}"')
    (workspace / "issueflow-workspace.toml").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    return workspace


def test_agent_resolve_falls_back_to_workspace_default(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """From the workspace root (no scaffold above), the default member wins."""
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: None)
    monkeypatch.setattr(gitutils_module, "git_available", lambda: False)

    workspace = _seed_workspace(tmp_path, default="alpha")

    result = runner.invoke(app, ["agent", "resolve", "-C", str(workspace), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["project_root"] == str((workspace / "alpha").resolve())
    assert payload["resolved_via_workspace_default"] is True
    assert payload["workspace_root"] == str(workspace.resolve())
    assert payload["workspace_default"] == "alpha"
    assert payload["workspace_members"] == [
        str((workspace / "alpha").resolve()),
        str((workspace / "beta").resolve()),
    ]


def test_agent_resolve_nearest_scaffold_beats_workspace_default(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Inside a member repo, that repo wins even when another is the default."""
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: None)
    monkeypatch.setattr(gitutils_module, "git_available", lambda: False)

    workspace = _seed_workspace(tmp_path, default="alpha")

    result = runner.invoke(
        app, ["agent", "resolve", "-C", str(workspace / "beta"), "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["project_root"] == str((workspace / "beta").resolve())
    assert payload["resolved_via_workspace_default"] is False
    # Workspace context is still reported for the agent's awareness.
    assert payload["workspace_default"] == "alpha"


def test_agent_resolve_no_default_still_fails_from_workspace_root(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without a default, the registry adds context but resolution still asks."""
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "remote_owner_repo", lambda _cwd: None)
    monkeypatch.setattr(gitutils_module, "git_available", lambda: False)

    workspace = _seed_workspace(tmp_path, default=None)

    result = runner.invoke(app, ["agent", "resolve", "-C", str(workspace), "--json"])

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["project_root"] is None
    assert payload["workspace_root"] == str(workspace.resolve())
    assert len(payload["workspace_members"]) == 2


def test_workspace_init_creates_registry(runner: CliRunner, tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    for name in ("alpha", "beta"):
        (workspace / name / ".issueflows").mkdir(parents=True)
    (workspace / "plain").mkdir()

    result = runner.invoke(
        app,
        ["workspace", "init", str(workspace), "--default", "beta", "--json"],
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["written"] is True
    assert payload["default"] == "beta"
    assert payload["members"] == ["alpha", "beta"]
    text = (workspace / "issueflow-workspace.toml").read_text(encoding="utf-8")
    assert 'default = "beta"' in text
    assert '"alpha"' in text
    assert '"plain"' not in text
    assert payload.get("code_workspace") is None
    assert not list(workspace.glob("*.code-workspace"))


def test_workspace_init_code_workspace_creates_file(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    for name in ("alpha", "beta"):
        (workspace / name / ".issueflows").mkdir(parents=True)

    result = runner.invoke(
        app,
        [
            "workspace",
            "init",
            str(workspace),
            "--default",
            "alpha",
            "--code-workspace",
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    cw = workspace / "workspace.code-workspace"
    assert cw.is_file()
    assert payload["code_workspace"]["path"] == str(cw)
    data = json.loads(cw.read_text(encoding="utf-8"))
    assert {f["path"] for f in data["folders"]} == {"alpha", "beta"}


def test_workspace_init_code_workspace_keeps_settings(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    for name in ("alpha", "beta"):
        (workspace / name / ".issueflows").mkdir(parents=True)
    existing = workspace / "cellpy.code-workspace"
    existing.write_text(
        json.dumps(
            {
                "folders": [{"path": "alpha"}, {"path": "extra"}],
                "settings": {"editor.tabSize": 2},
            },
            indent="\t",
        )
        + "\n",
        encoding="utf-8",
    )

    result = runner.invoke(
        app,
        [
            "workspace",
            "init",
            str(workspace),
            "--default",
            "alpha",
            "--code-workspace",
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    data = json.loads(existing.read_text(encoding="utf-8"))
    paths = [f["path"] for f in data["folders"]]
    assert "alpha" in paths
    assert "beta" in paths
    assert "extra" in paths
    assert data["settings"]["editor.tabSize"] == 2


def test_workspace_init_code_workspace_ambiguous(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    (workspace / "alpha" / ".issueflows").mkdir(parents=True)
    (workspace / "a.code-workspace").write_text("{}\n", encoding="utf-8")
    (workspace / "b.code-workspace").write_text("{}\n", encoding="utf-8")

    result = runner.invoke(
        app,
        ["workspace", "init", str(workspace), "--code-workspace", "--json"],
    )
    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert "multiple" in payload["error"]
    assert payload["written"] is False
    assert not (workspace / "issueflow-workspace.toml").exists()
    assert json.loads((workspace / "a.code-workspace").read_text()) == {}
    assert json.loads((workspace / "b.code-workspace").read_text()) == {}


def test_workspace_init_code_workspace_path_disambiguates(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    (workspace / "alpha" / ".issueflows").mkdir(parents=True)
    (workspace / "a.code-workspace").write_text("{}\n", encoding="utf-8")
    (workspace / "b.code-workspace").write_text("{}\n", encoding="utf-8")

    result = runner.invoke(
        app,
        [
            "workspace",
            "init",
            str(workspace),
            "--code-workspace-path",
            "b.code-workspace",
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    data = json.loads((workspace / "b.code-workspace").read_text(encoding="utf-8"))
    assert data["folders"] == [{"path": "alpha"}]
    assert json.loads((workspace / "a.code-workspace").read_text()) == {}


def test_workspace_init_code_workspace_force_drops_extra_folders(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    (workspace / "alpha" / ".issueflows").mkdir(parents=True)
    existing = workspace / "cellpy.code-workspace"
    existing.write_text(
        json.dumps(
            {
                "folders": [
                    {"path": "alpha"},
                    {"path": "extra"},
                    {"path": "/abs/keep"},
                ],
                "settings": {"editor.tabSize": 2},
            },
            indent="\t",
        )
        + "\n",
        encoding="utf-8",
    )
    (workspace / "issueflow-workspace.toml").write_text(
        '[workspace]\ndefault = "alpha"\nmembers = ["alpha"]\n',
        encoding="utf-8",
    )

    result = runner.invoke(
        app,
        [
            "workspace",
            "init",
            str(workspace),
            "--default",
            "alpha",
            "--force",
            "--code-workspace",
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    data = json.loads(existing.read_text(encoding="utf-8"))
    assert [f["path"] for f in data["folders"]] == ["alpha", "/abs/keep"]
    assert data["settings"]["editor.tabSize"] == 2


def test_workspace_init_code_workspace_invalid_json_refuses(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    (workspace / "alpha" / ".issueflows").mkdir(parents=True)
    existing = workspace / "cellpy.code-workspace"
    existing.write_text("{ not json\n", encoding="utf-8")

    result = runner.invoke(
        app,
        ["workspace", "init", str(workspace), "--code-workspace", "--json"],
    )
    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert "invalid JSON" in payload["error"]
    assert payload["written"] is False
    assert not (workspace / "issueflow-workspace.toml").exists()
    assert existing.read_text(encoding="utf-8") == "{ not json\n"


def test_workspace_init_single_member_becomes_default(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    (workspace / "solo" / ".issueflows").mkdir(parents=True)

    result = runner.invoke(app, ["workspace", "init", str(workspace), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["default"] == "solo"


def test_workspace_init_refuses_unknown_default(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    (workspace / "alpha" / ".issueflows").mkdir(parents=True)

    result = runner.invoke(
        app, ["workspace", "init", str(workspace), "--default", "nope", "--json"]
    )

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["written"] is False
    assert "nope" in payload["error"]
    assert not (workspace / "issueflow-workspace.toml").exists()


def test_workspace_init_refuses_without_members(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    (workspace / "plain").mkdir(parents=True)

    result = runner.invoke(app, ["workspace", "init", str(workspace), "--json"])

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["written"] is False


def test_workspace_init_refuses_overwrite_without_force(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    (workspace / "alpha" / ".issueflows").mkdir(parents=True)
    registry = workspace / "issueflow-workspace.toml"
    registry.write_text("# hand-written\n[workspace]\n", encoding="utf-8")

    result = runner.invoke(app, ["workspace", "init", str(workspace), "--json"])
    assert result.exit_code == 1
    assert "hand-written" in registry.read_text(encoding="utf-8")

    result = runner.invoke(
        app, ["workspace", "init", str(workspace), "--force", "--json"]
    )
    assert result.exit_code == 0, result.output
    assert "hand-written" not in registry.read_text(encoding="utf-8")


def _git_init(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["git", "init"],
        cwd=path,
        check=True,
        capture_output=True,
        text=True,
    )


def test_workspace_bootstrap_classify_only_does_not_write(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    _git_init(workspace / "alpha")
    _git_init(workspace / "beta")
    (workspace / "alpha" / ".issueflows").mkdir()
    (workspace / "plain").mkdir()

    result = runner.invoke(app, ["workspace", "bootstrap", str(workspace), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["applied"] is False
    assert payload["workspace_written"] is False
    assert not (workspace / "issueflow-workspace.toml").exists()
    assert not (workspace / ".issueflows").exists()
    assert not (workspace / "beta" / ".issueflows").exists()
    statuses = {c["name"]: c["status"] for c in payload["children"]}
    assert statuses["alpha"] == "scaffolded"
    assert statuses["beta"] == "unscaffolded"
    assert statuses["plain"] == "skipped"
    assert payload["default"] is None
    assert payload["proposed_default"] == "alpha"
    assert payload["next_command"] == (
        f"issue-flow workspace bootstrap {workspace.resolve()} --yes --default alpha"
    )
    assert not list(workspace.glob("*.code-workspace"))


def test_workspace_bootstrap_classify_only_ignores_code_workspace_flag(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    _git_init(workspace / "alpha")
    (workspace / "alpha" / ".issueflows").mkdir()

    result = runner.invoke(
        app,
        ["workspace", "bootstrap", str(workspace), "--code-workspace", "--json"],
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["applied"] is False
    assert payload["workspace_written"] is False
    assert not list(workspace.glob("*.code-workspace"))


def test_workspace_bootstrap_yes_inits_and_writes_toml(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    _git_init(workspace / "alpha")
    _git_init(workspace / "beta")

    result = runner.invoke(
        app,
        [
            "workspace",
            "bootstrap",
            str(workspace),
            "--yes",
            "--default",
            "alpha",
            "--skip-dep-check",
            "--json",
        ],
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["applied"] is True
    assert payload["workspace_written"] is True
    assert payload["default"] == "alpha"
    assert payload["fail_count"] == 0
    assert (workspace / "alpha" / ".issueflows").is_dir()
    assert (workspace / "beta" / ".issueflows").is_dir()
    assert not (workspace / ".issueflows").exists()
    text = (workspace / "issueflow-workspace.toml").read_text(encoding="utf-8")
    assert 'default = "alpha"' in text
    assert (
        workspace / "alpha" / ".cursor" / "skills" / "iflow-setup" / "SKILL.md"
    ).is_file()


def test_workspace_bootstrap_yes_requires_default_when_many_members(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    _git_init(workspace / "alpha")
    _git_init(workspace / "beta")

    result = runner.invoke(
        app,
        [
            "workspace",
            "bootstrap",
            str(workspace),
            "--yes",
            "--skip-dep-check",
            "--json",
        ],
    )

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["applied"] is True
    assert payload["workspace_written"] is False
    assert "--default" in payload["error"]
    assert payload["proposed_default"] == "alpha"
    assert "--default alpha" in payload["error"]
    assert payload["next_command"] == (
        f"issue-flow workspace bootstrap {workspace.resolve()} --yes --default alpha"
    )
    assert not (workspace / "alpha" / ".issueflows").exists()
    assert not (workspace / "issueflow-workspace.toml").exists()


def test_workspace_bootstrap_refuses_without_git_members(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    (workspace / "plain").mkdir(parents=True)

    result = runner.invoke(app, ["workspace", "bootstrap", str(workspace), "--json"])

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["workspace_written"] is False
    assert "no git member" in payload["error"]


def test_workspace_help_lists_bootstrap(runner: CliRunner) -> None:
    result = runner.invoke(app, ["workspace", "--help"])
    assert result.exit_code == 0
    assert "bootstrap" in _plain(result.stdout)


def test_workspace_bootstrap_default_help_says_folder_name(
    runner: CliRunner,
) -> None:
    result = runner.invoke(app, ["workspace", "bootstrap", "--help"])
    assert result.exit_code == 0
    assert "folder name" in _plain(result.stdout)


def test_workspace_bootstrap_yes_refreshes_stale_members(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    _git_init(workspace / "alpha")
    (workspace / "alpha" / ".issueflows").mkdir()
    _git_init(workspace / "gamma")
    (workspace / "gamma" / ".issueflows").mkdir()
    (workspace / "issueflow-workspace.toml").write_text(
        '[workspace]\ndefault = "alpha"\nmembers = ["alpha"]\n',
        encoding="utf-8",
    )

    dry = runner.invoke(app, ["workspace", "bootstrap", str(workspace), "--json"])
    assert dry.exit_code == 0, dry.output
    dry_payload = _json(dry.stdout)
    assert dry_payload["missing_from_toml"] == ["gamma"]

    result = runner.invoke(
        app,
        [
            "workspace",
            "bootstrap",
            str(workspace),
            "--yes",
            "--default",
            "alpha",
            "--skip-dep-check",
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["workspace_written"] is True
    assert "gamma" in payload["missing_from_toml"]
    text = (workspace / "issueflow-workspace.toml").read_text(encoding="utf-8")
    assert 'default = "alpha"' in text
    assert "gamma" in text


def test_workspace_bootstrap_yes_code_workspace_keeps_extra_folders(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    _git_init(workspace / "alpha")
    (workspace / "alpha" / ".issueflows").mkdir()
    _git_init(workspace / "gamma")
    (workspace / "gamma" / ".issueflows").mkdir()
    existing = workspace / "cellpy.code-workspace"
    existing.write_text(
        json.dumps(
            {
                "folders": [{"path": "alpha"}, {"path": "extra"}],
                "extensions": {"recommendations": ["ms-python.python"]},
            },
            indent="\t",
        )
        + "\n",
        encoding="utf-8",
    )

    result = runner.invoke(
        app,
        [
            "workspace",
            "bootstrap",
            str(workspace),
            "--yes",
            "--default",
            "alpha",
            "--code-workspace",
            "--skip-dep-check",
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    data = json.loads(existing.read_text(encoding="utf-8"))
    paths = [f["path"] for f in data["folders"]]
    assert "alpha" in paths
    assert "gamma" in paths
    assert "extra" in paths
    assert data["extensions"]["recommendations"] == ["ms-python.python"]


def _seed_scaffolded_workspace(tmp_path: Path) -> Path:
    """Workspace with two fully scaffolded members and a registry file."""
    from issue_flow.init import run_init

    workspace = tmp_path / "workspace"
    for name in ("alpha", "beta"):
        run_init(workspace / name)
    (workspace / "issueflow-workspace.toml").write_text(
        '[workspace]\ndefault = "alpha"\n', encoding="utf-8"
    )
    return workspace


def test_workspace_update_refreshes_all_members(
    runner: CliRunner, tmp_path: Path
) -> None:
    workspace = _seed_scaffolded_workspace(tmp_path)
    rule = workspace / "alpha" / ".cursor" / "rules" / "issueflow-rules.mdc"
    rule.write_text("stale custom content", encoding="utf-8")

    result = runner.invoke(
        app,
        ["workspace", "update", str(workspace), "--skip-dep-check", "--json"],
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["ok"] is True
    assert payload["ok_count"] == 2
    assert payload["fail_count"] == 0
    assert len(payload["members"]) == 2
    assert all(m["ok"] for m in payload["members"])
    assert "stale custom content" not in rule.read_text(encoding="utf-8")
    beta_rule = workspace / "beta" / ".cursor" / "rules" / "issueflow-rules.mdc"
    assert beta_rule.is_file()


def test_workspace_update_without_registry_fails(
    runner: CliRunner, tmp_path: Path
) -> None:
    bare = tmp_path / "nowhere"
    bare.mkdir()

    result = runner.invoke(
        app,
        ["workspace", "update", str(bare), "--skip-dep-check", "--json"],
    )

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["ok"] is False
    assert "issueflow-workspace.toml" in payload["error"]


def test_workspace_update_partial_failure_continues(
    runner: CliRunner, tmp_path: Path
) -> None:
    from issue_flow.init import run_init

    workspace = tmp_path / "workspace"
    run_init(workspace / "alpha")
    bad = workspace / "beta"
    (bad / ".issueflows").mkdir(parents=True)
    (bad / ".issueflows" / "config.toml").write_text(
        '[issueflow]\nmode = "nonexistent-mode"\n', encoding="utf-8"
    )
    (workspace / "issueflow-workspace.toml").write_text(
        '[workspace]\nmembers = ["alpha", "beta"]\n', encoding="utf-8"
    )
    alpha_rule = workspace / "alpha" / ".cursor" / "rules" / "issueflow-rules.mdc"
    alpha_rule.write_text("STALE_MARKER_ONLY", encoding="utf-8")

    result = runner.invoke(
        app,
        ["workspace", "update", str(workspace), "--skip-dep-check", "--json"],
    )

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["ok"] is False
    assert payload["ok_count"] == 1
    assert payload["fail_count"] == 1
    by_name = {m["name"]: m for m in payload["members"]}
    assert by_name["alpha"]["ok"] is True
    assert by_name["beta"]["ok"] is False
    assert "STALE_MARKER_ONLY" not in alpha_rule.read_text(encoding="utf-8")


def test_workspace_help_lists_update(runner: CliRunner) -> None:
    result = runner.invoke(app, ["workspace", "--help"])
    assert result.exit_code == 0
    assert "update" in _plain(result.stdout)


# ---------------------------------------------------------------------------
# config sub-app
# ---------------------------------------------------------------------------


def _clear_issueflow_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in (
        "ISSUEFLOW_MODE",
        "ISSUEFLOW_CAVEMAN_DEFAULT",
        "ISSUEFLOW_GRILL_ME_DEFAULT",
        "ISSUEFLOW_LABEL_FLOWS",
        "ISSUEFLOW_YOLO_LABEL",
        "ISSUEFLOW_CHECKS_WATCH_MINUTES",
        "ISSUEFLOW_LINGUIST_ATTRIBUTES",
        "ISSUEFLOW_REMIND_CLEANUP",
        "ISSUEFLOW_ON_BLEEDING_EDGE",
        "ISSUEFLOW_SUGGEST_GRAPHIFY",
        "ISSUEFLOW_AUTO_SWITCHBACK",
        "ISSUEFLOW_AUTO_REMOVE_WORKTREE",
        "ISSUEFLOW_PR_MERGE_METHOD",
        "ISSUEFLOW_CYCLE_MAX_ISSUES",
        "ISSUEFLOW_CONFIRM_VERSION_BUMP",
        "ISSUEFLOW_RUFF_AUTOFIX",
        "ISSUEFLOW_AUTO_CLOSE",
        "ISSUEFLOW_CONFIRM_CHANGELOG_UPDATE",
        "ISSUEFLOW_DEFER_CHANGELOG",
    ):
        monkeypatch.delenv(var, raising=False)


def test_config_help_lists_add(runner: CliRunner) -> None:
    result = runner.invoke(app, ["config", "--help"])
    assert result.exit_code == 0
    assert "add" in _plain(result.stdout)


def test_config_add_creates_defaults(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import tomllib

    _clear_issueflow_env(monkeypatch)

    result = runner.invoke(app, ["config", "add", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["written"] is True
    assert payload["overwritten"] is False
    assert payload["mode"] == "standard"
    assert payload["caveman_default"] is False
    assert payload["grill_me_default"] is False
    assert payload["label_flows"] is True
    assert payload["yolo_label"] == "yolo"
    assert payload["ops_label"] == "ops"
    assert payload["publish_label"] == "publish"
    assert payload["checks_watch_minutes"] == 15
    assert payload["linguist_attributes"] is False
    assert payload["remind_cleanup"] is True
    assert payload["noob"] is False
    assert payload["cleanup_include_github"] is False
    assert payload["cleanup_yes_a1"] is False
    assert payload["cleanup_yes_a2"] is False
    assert payload["on_bleeding_edge"] is False
    assert payload["suggest_graphify"] is True
    assert payload["auto_graphify_on_plan"] is False
    assert payload["graphify_gitignored"] is False
    assert payload["auto_switchback"] is True
    assert payload["auto_remove_worktree"] is True
    assert payload["worktree_first"] is True
    assert payload["pr_merge_method"] == "squash"
    assert payload["cycle_max_issues"] == 10
    assert payload["cycle_onfail"] == "stop"
    assert payload["auto_adversarial_loops"] == 2
    assert payload["confirm_version_bump"] is False
    assert payload["ruff_autofix"] is True
    assert payload["auto_close"] is False
    assert payload["auto_cleanup"] is False
    assert payload["early_pr"] is False
    assert payload["fix_auto_name"] is False
    assert payload["confirm_changelog_update"] is False
    assert payload["defer_changelog"] is False
    assert payload["essential_tests"] is False
    assert payload["test_runner"] == "pytest"
    assert payload["essential_marker"] == "essential"
    assert payload["essential_review"] == "close"

    cfg = tmp_path / ".issueflows" / "config.toml"
    assert cfg.is_file()
    data = tomllib.loads(cfg.read_text(encoding="utf-8"))
    assert data["issueflow"]["mode"] == "standard"
    assert data["issueflow"]["caveman_default"] is False
    assert data["issueflow"]["grill_me_default"] is False
    assert data["issueflow"]["label_flows"] is True
    assert data["issueflow"]["yolo_label"] == "yolo"
    assert data["issueflow"]["ops_label"] == "ops"
    assert data["issueflow"]["publish_label"] == "publish"
    assert data["issueflow"]["checks_watch_minutes"] == 15
    assert data["issueflow"]["linguist_attributes"] is False
    assert data["issueflow"]["remind_cleanup"] is True
    assert data["issueflow"]["noob"] is False
    assert data["issueflow"]["cleanup_include_github"] is False
    assert data["issueflow"]["cleanup_yes_a1"] is False
    assert data["issueflow"]["cleanup_yes_a2"] is False
    assert data["issueflow"]["on_bleeding_edge"] is False
    assert data["issueflow"]["auto_remove_worktree"] is True
    assert data["issueflow"]["worktree_first"] is True
    assert data["issueflow"]["pr_merge_method"] == "squash"
    assert data["issueflow"]["cycle_max_issues"] == 10
    assert data["issueflow"]["cycle_onfail"] == "stop"
    assert data["issueflow"]["auto_adversarial_loops"] == 2
    assert data["issueflow"]["early_pr"] is False
    assert data["issueflow"]["fix_auto_name"] is False
    assert data["issueflow"]["essential_tests"] is False
    assert data["issueflow"]["test_runner"] == "pytest"
    assert data["issueflow"]["essential_marker"] == "essential"
    assert data["issueflow"]["essential_review"] == "close"


def test_config_add_reads_env(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import tomllib

    monkeypatch.setenv("ISSUEFLOW_MODE", "simple")
    monkeypatch.setenv("ISSUEFLOW_CAVEMAN_DEFAULT", "true")
    monkeypatch.delenv("ISSUEFLOW_GRILL_ME_DEFAULT", raising=False)
    monkeypatch.setenv("ISSUEFLOW_LABEL_FLOWS", "false")
    monkeypatch.setenv("ISSUEFLOW_YOLO_LABEL", "fast-track")
    monkeypatch.setenv("ISSUEFLOW_CHECKS_WATCH_MINUTES", "40")
    monkeypatch.setenv("ISSUEFLOW_LINGUIST_ATTRIBUTES", "true")

    result = runner.invoke(app, ["config", "add", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 0, result.output
    cfg = tmp_path / ".issueflows" / "config.toml"
    data = tomllib.loads(cfg.read_text(encoding="utf-8"))
    assert data["issueflow"]["mode"] == "simple"
    assert data["issueflow"]["caveman_default"] is True
    assert data["issueflow"]["grill_me_default"] is False
    assert data["issueflow"]["label_flows"] is False
    assert data["issueflow"]["yolo_label"] == "fast-track"
    assert data["issueflow"]["checks_watch_minutes"] == 40
    assert data["issueflow"]["linguist_attributes"] is True


def test_config_add_does_not_clobber_without_force(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _clear_issueflow_env(monkeypatch)
    cfg = tmp_path / ".issueflows" / "config.toml"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    original = (
        "[issueflow]\n"
        'mode = "simple"\n'
        "caveman_default = true\n\n"
        "# hand-added comment\n"
        "[modes.mine]\n"
        'extends = "simple"\n'
    )
    cfg.write_text(original, encoding="utf-8")

    result = runner.invoke(app, ["config", "add", "-C", str(tmp_path), "--json"])

    assert result.exit_code == 1
    payload = _json(result.stdout)
    assert payload["written"] is False
    # File untouched.
    assert cfg.read_text(encoding="utf-8") == original


def test_config_add_force_upserts_and_preserves(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import tomllib

    _clear_issueflow_env(monkeypatch)
    cfg = tmp_path / ".issueflows" / "config.toml"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(
        '[issueflow]\nmode = "simple"\n\n# keep me\n[modes.mine]\nextends = "simple"\n',
        encoding="utf-8",
    )

    result = runner.invoke(
        app, ["config", "add", "-C", str(tmp_path), "--force", "--json"]
    )

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["written"] is True
    assert payload["overwritten"] is True

    text = cfg.read_text(encoding="utf-8")
    data = tomllib.loads(text)
    # The [issueflow] keys are upserted to env/defaults.
    assert data["issueflow"]["mode"] == "standard"
    assert data["issueflow"]["caveman_default"] is False
    assert data["issueflow"]["grill_me_default"] is False
    assert data["issueflow"]["label_flows"] is True
    assert data["issueflow"]["yolo_label"] == "yolo"
    assert data["issueflow"]["checks_watch_minutes"] == 15
    # User content preserved.
    assert "# keep me" in text
    assert data["modes"]["mine"]["extends"] == "simple"


def test_status_local_json(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: None)
    _seed_issue(tmp_path, 7, plan=True, status="- [x] Done\n", title="Done one")

    result = runner.invoke(app, ["status", str(tmp_path), "--local", "--json"])

    assert result.exit_code == 0, result.output
    payload = _json(result.stdout)
    assert payload["focus"]["number"] == 7
    assert payload["focus"]["stage"] == "close"
    assert payload["github"] is None
    assert payload["cycle_active"] is False


def test_status_reports_in_flight_cycle(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A cycle_status.md in current-issues is reported as an in-flight cycle."""
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: None)
    current = tmp_path / ".issueflows" / "01-current-issues"
    current.mkdir(parents=True)
    (current / "cycle_status.md").write_text(
        "# Cycle\n- [ ] #12 — thing — pending\n", encoding="utf-8"
    )

    result = runner.invoke(app, ["status", str(tmp_path), "--local", "--json"])

    assert result.exit_code == 0, result.output
    assert _json(result.stdout)["cycle_active"] is True


def test_status_text_escapes_malicious_title(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A title with Rich markup must not crash the text report or be interpreted."""
    from issue_flow import gitutils as gitutils_module

    monkeypatch.setattr(gitutils_module, "current_branch", lambda _cwd: None)
    # `[/]` is invalid Rich markup and would raise MarkupError if not escaped.
    _seed_issue(tmp_path, 3, plan=True, title="[/]evil [bold]oops")

    result = runner.invoke(app, ["status", str(tmp_path), "--local"])

    assert result.exit_code == 0, result.output
    # The literal markup survives as text rather than being interpreted.
    assert "[/]evil" in result.stdout
