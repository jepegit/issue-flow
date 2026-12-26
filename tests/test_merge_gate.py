"""The gate for merging without a person: ``agent pr-ready --hands-off / --yolo``."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest
from rich.console import Console

from issue_flow import agent, evidence, gitutils, merge_gate

pytestmark = pytest.mark.skipif(
    not gitutils.git_available(), reason="git is not on PATH"
)

GREEN = [
    {
        "name": "tests",
        "workflowName": "CI",
        "status": "COMPLETED",
        "conclusion": "SUCCESS",
    }
]
BOT_ONLY = [{"name": "bot", "status": "COMPLETED", "conclusion": "SUCCESS"}]
RED = [{"name": "tests", "status": "COMPLETED", "conclusion": "FAILURE"}]
RUNNING = [{"name": "tests", "status": "IN_PROGRESS", "conclusion": ""}]


def _git(cwd: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    )
    return done.stdout.strip()


def _commit(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "-m", f"Change {name}")


def _record_passing_tests(root: Path) -> None:
    ignore = [".issueflows", "graphify-out"]
    code_hash = evidence.code_hash(root, ignore=ignore)
    assert evidence.save(root, {"passed": True, "code_hash": code_hash})


@pytest.fixture
def work(tmp_path: Path) -> Path:
    """Branch ``7-feature``, one small change ahead of ``origin/main``, tested."""
    root = tmp_path / "work"
    root.mkdir()
    _git(root, "init", "--initial-branch=main")
    _git(root, "config", "user.name", "Test")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "remote", "add", "origin", "https://github.com/acme/widgets.git")
    _commit(root, "module.py", "VALUE = 1\n")
    _git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    _git(root, "switch", "-c", "7-feature")
    _commit(root, "module.py", "VALUE = 2\n")
    _record_passing_tests(root)
    return root


@pytest.fixture
def ready(work: Path, monkeypatch: pytest.MonkeyPatch):
    """Call ``pr-ready`` for a PR that GitHub itself would let through."""

    def call(mode: str = "yolo", **pr_fields: Any) -> tuple[int, dict[str, Any]]:
        pr = {
            "number": 9,
            "baseRefName": "main",
            "state": "OPEN",
            "mergeable": "MERGEABLE",
            "mergeStateStatus": "CLEAN",
            "headRefOid": _git(work, "rev-parse", "HEAD"),
            "statusCheckRollup": GREEN,
            **pr_fields,
        }
        payloads: list[dict[str, Any]] = []
        monkeypatch.setattr(gitutils, "gh_available", lambda: True)
        monkeypatch.setattr(gitutils, "gh_pr_view", lambda *_a, **_k: pr)
        monkeypatch.setattr(agent, "_emit_json", lambda _c, p: payloads.append(p))
        code = agent.run_pr_ready(
            work, Console(), 9, watch=False, as_json=True, **{mode: True}
        )
        return code, payloads[-1]

    return call


def test_small_tested_green_change_is_ready(ready, work: Path) -> None:
    code, payload = ready()

    assert (code, payload["state"]) == (0, "ready")
    assert payload["evidence"] == "fresh"
    assert payload["ci"] == "present"
    assert payload["head"] == _git(work, "rev-parse", "HEAD")
    assert (payload["changed_files"], payload["changed_lines"]) == (1, 2)


@pytest.mark.parametrize("mode", ["hands_off", "yolo"])
@pytest.mark.parametrize(("checks", "state"), [(RED, "blocked"), (RUNNING, "pending")])
def test_red_or_pending_ci_stops_the_merge_without_branch_protection(
    ready, mode: str, checks: list, state: str
) -> None:
    """GitHub reports UNSTABLE + MERGEABLE here: it would accept the merge."""
    code, payload = ready(mode, statusCheckRollup=checks, mergeStateStatus="UNSTABLE")
    assert (code, payload["state"]) == (1, state)


def test_no_ci_is_reported_but_does_not_block(ready) -> None:
    code, payload = ready(statusCheckRollup=[])

    assert (code, payload["state"], payload["ci"]) == (0, "ready", "none")
    assert any("no CI" in note for note in payload["notes"])


@pytest.mark.parametrize("checks", [[], BOT_ONLY])
def test_configured_ci_that_has_not_reported_is_pending(
    ready, work: Path, checks: list
) -> None:
    _commit(work, ".github/workflows/ci.yml", "on: [push, pull_request]\n")
    _record_passing_tests(work)

    code, payload = ready(statusCheckRollup=checks)
    assert (code, payload["state"], payload["ci"]) == (1, "pending", "waiting")


def test_watch_needs_two_ready_looks_so_a_follow_up_job_can_appear(
    work: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pr = {
        "number": 9,
        "baseRefName": "main",
        "state": "OPEN",
        "mergeable": "MERGEABLE",
        "mergeStateStatus": "CLEAN",
        "headRefOid": _git(work, "rev-parse", "HEAD"),
    }
    views = [{**pr, "statusCheckRollup": checks} for checks in (GREEN, GREEN + RED)]
    payloads: list[dict[str, Any]] = []
    monkeypatch.setattr(gitutils, "gh_available", lambda: True)
    monkeypatch.setattr(gitutils, "gh_pr_view", lambda *_a, **_k: views.pop(0))
    monkeypatch.setattr(agent, "_emit_json", lambda _c, p: payloads.append(p))

    code = agent.run_pr_ready(
        work,
        Console(),
        9,
        watch=True,
        as_json=True,
        hands_off=True,
        sleep_fn=lambda _s: None,
    )
    assert (code, payloads[-1]["state"], views) == (1, "blocked", [])


def test_code_committed_after_the_tests_blocks(ready, work: Path) -> None:
    _commit(work, "module.py", "VALUE = 3\n")

    code, payload = ready()
    assert (code, payload["state"], payload["evidence"]) == (1, "blocked", "stale")


def test_uncommitted_fix_does_not_count_as_tested(ready, work: Path) -> None:
    """Tests passed on the working tree, but the PR lacks the edit."""
    (work / "module.py").write_text("VALUE = 3\n", encoding="utf-8")
    _record_passing_tests(work)

    assert ready()[1]["state"] == "blocked"


def test_missing_evidence_blocks_even_when_ci_is_green(ready, work: Path) -> None:
    (work / ".git" / evidence.EVIDENCE_FILE).unlink()

    code, payload = ready("hands_off")
    assert (code, payload["evidence"]) == (1, "missing")


def test_unpushed_commit_is_pending(ready) -> None:
    code, payload = ready(headRefOid="0" * 40)
    assert (code, payload["state"]) == (1, "pending")


def test_merged_pr_is_a_success(ready) -> None:
    code, payload = ready(state="MERGED")
    assert (code, payload["state"]) == (0, "merged")


def test_size_limit_applies_to_yolo_only(ready, work: Path) -> None:
    _commit(work, "big.py", "X = 1\n" * 401)
    _record_passing_tests(work)

    code, payload = ready("yolo")
    assert (code, payload["state"]) == (1, "blocked")
    assert any("yolo_max_lines is 400" in note for note in payload["notes"])
    assert ready("hands_off")[0] == 0


def test_lock_and_tracking_files_do_not_count_towards_the_size(
    ready, work: Path
) -> None:
    _commit(work, "uv.lock", "x\n" * 1000)
    _commit(work, ".issueflows/01-current-issues/issue7_plan.md", "x\n" * 1000)
    _record_passing_tests(work)

    code, payload = ready()
    assert (code, payload["changed_files"]) == (0, 1), payload


def test_files_missing_from_the_plan_are_reported_not_blocked(
    ready, work: Path
) -> None:
    plan = "# Plan\n\n## Files to touch\n\n- `other.py` — x\n\n## Test strategy\n"
    _commit(work, ".issueflows/03-solved-issues/issue7_plan.md", plan)

    code, payload = ready()
    assert code == 0
    assert payload["unplanned_files"] == ["module.py"]


def test_planned_paths_match_files_folders_and_patterns() -> None:
    plan = (
        "### Files to touch\n\n- `src/a.py`, `docs/`\n- `tests/test_*.py`\n"
        "- call `run`\n\n### Test strategy\n\n- `src/late.py`\n"
    )
    planned = merge_gate.planned_paths(plan)
    assert planned == ["src/a.py", "docs/", "tests/test_*.py"]
    files = ["src/a.py", "docs/x.md", "tests/test_b.py", "src/late.py"]
    assert merge_gate.unplanned_files(files, planned) == ["src/late.py"]


def test_renamed_and_binary_files_are_measured(work: Path) -> None:
    _git(work, "mv", "module.py", "renamed.py")
    (work / "image.bin").write_bytes(b"\0\1\2")
    _git(work, "add", ".")
    _git(work, "commit", "-m", "Rename")

    stats = gitutils.diff_numstat(work, "origin/main")
    assert stats is not None
    assert stats["image.bin"] == 0
    assert "renamed.py" in stats


@pytest.mark.parametrize(
    ("workflow", "expected"),
    [
        ("on: [pull_request]\n", True),
        ("on: push\n", True),
        ("on:\n  push:\n    branches: [main]\n", False),
        ("on:\n  push:\n    branches: ['**']\n", True),
        ("on:\n  push:\n    branches:\n      - main\n      - '*'\n", True),
        ("on:\n  push:\n    branches: '**'\n", True),
        ("on:\n  push:\n    branches: # all\n      # any\n      - '**'\n", True),
        ("on:\n  push:\n    tags: ['*']\n", False),
        ("on:\n  push:\n    branches: [main]\n    paths: ['**']\n", False),
        ("on:\n  push:\n    branches:\n      - main\n    paths:\n      - '*'\n", False),
        ("on:\n  schedule:\n    - cron: '0 3 * * 1'\n", False),
    ],
)
def test_ci_detection(tmp_path: Path, workflow: str, expected: bool) -> None:
    folder = tmp_path / ".github" / "workflows"
    folder.mkdir(parents=True)
    (folder / "ci.yml").write_text(workflow, encoding="utf-8")
    assert merge_gate.expects_pr_workflows(tmp_path) is expected
