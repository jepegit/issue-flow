"""Everything an agent needs to start a step, behind ``issue-flow agent brief``.

One read-only call answers what each skill used to explain in prose: which
repository, issue and branch, which test command, what the plan says, and what
comes next. ``blockers`` lists what a person must settle before work starts.
"""

from __future__ import annotations

import re
import shlex
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.markup import escape

from issue_flow import agent, evidence, handoff, tracking, verify
from issue_flow.config import Settings

# Plan sections worth repeating at the start of a step, matched on the heading.
PLAN_SECTIONS = ("goal", "acceptance criteria", "steps", "open questions")
MAX_SECTION_CHARS = 1500

_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)


def plan_excerpt(text: str) -> dict[str, str]:
    """The :data:`PLAN_SECTIONS` of a plan, by lower-case heading.

    Long sections are cut, and say so: the plan file stays the full source.
    """
    parts = _HEADING_RE.split(text)
    excerpt: dict[str, str] = {}
    for heading, body in zip(parts[1::2], parts[2::2]):
        name, content = heading.lower(), body.strip()
        if name not in PLAN_SECTIONS or not content:
            continue
        if len(content) > MAX_SECTION_CHARS:
            content = content[:MAX_SECTION_CHARS] + "\n[cut; read the plan file]"
        excerpt[name] = content
    return excerpt


def brief_payload(start: Path, number: int | None = None) -> dict[str, Any]:
    """Collect the brief. ``number`` overrides the issue inferred from the branch."""
    resolved = agent.resolve_payload(start, None)
    payload: dict[str, Any] = {
        "project_root": resolved["project_root"],
        "repo": resolved["repo"],
        "blockers": [],
        "notes": [],
    }
    if resolved["project_root"] is None:
        members = resolved["workspace_members"]
        payload["blockers"].append(
            f"several repositories here: {', '.join(members)}; ask which one, then "
            "pass it with `-C <path>`"
            if members
            else "no issue-flow project found here; pass the repository with `-C <path>`"
        )
        return payload

    root = Path(resolved["project_root"])
    settings = Settings()
    if resolved["resolved_via_workspace_default"]:
        payload["notes"].append("using the workspace's default repository")
    if resolved["repo"] is None:
        payload["notes"].append("no GitHub remote found for `origin`")

    state = agent.state_payload(root, number)
    branch = agent.preflight_payload(root)
    payload["notes"] += branch["notes"]
    if state["ambiguous"]:
        candidates = ", ".join(f"#{n}" for n in state["candidates"])
        payload["blockers"].append(
            f"several issues are open here: {candidates}; ask which one, then pass "
            "its number"
        )

    argv = verify.detect_test_command(root, settings.resolve_test_command(root))
    checked = evidence.check(root, ignore=agent.evidence_ignore(root, settings))
    payload |= {
        "issue": state["focus"],
        "stage": state["stage"],
        "next_command": state["next_command"],
        "branch": resolved["branch"],
        "default_branch": resolved["default_branch"],
        "on_default_branch": resolved["branch"] == resolved["default_branch"],
        "clean": branch.get("clean"),
        "dirty_paths": branch.get("dirty_paths", []),
        "issueflows_only": branch.get("issueflows_only"),
        "ahead": branch.get("ahead"),
        "behind": branch.get("behind"),
        "stale_branch": branch.get("stale", False),
        "test_command": shlex.join(argv) if argv else None,
        "tests": {"state": checked.state, "reason": checked.reason},
        "files": {},
        "plan": {},
        "handoff": None,
    }
    if argv is None:
        payload["notes"].append(
            "no test command found; set one with "
            "`issue-flow config set test_command '<command>'`"
        )
    if state["focus"] is not None:
        _add_issue_files(payload, root, settings, state["focus"])
    return payload


def _add_issue_files(
    payload: dict[str, Any], root: Path, settings: Settings, number: int
) -> None:
    current = root / settings.issueflows_dir / settings.current_issues_folder
    group = tracking.group_issue_files(current).get(number)
    if group is None:
        return
    status = group.status_files[0] if group.status_files else None
    payload["files"] = {
        name: path.relative_to(root).as_posix()
        for name, path in (
            ("original", group.original),
            ("plan", group.plan),
            ("status", status),
        )
        if path is not None
    }
    if group.plan is not None:
        payload["plan"] = plan_excerpt(group.plan.read_text(encoding="utf-8"))
    stuck = handoff.handoff_path(current, number)
    if handoff.is_open(stuck):
        payload["handoff"] = stuck.relative_to(root).as_posix()
        payload["notes"].append(
            f"an earlier session got stuck: read {payload['handoff']} first, and try "
            "something it did not"
        )


def run_brief(
    start: Path, console: Console, *, number: int | None, as_json: bool
) -> int:
    """Print the brief. Exit 1 when a person must settle something first."""
    payload = brief_payload(start, number)
    if as_json:
        agent._emit_json(console, payload)
    else:
        _render(console, payload)
    return 1 if payload["blockers"] else 0


def _render(console: Console, payload: dict[str, Any]) -> None:
    def line(label: str, value: object) -> None:
        console.print(f"[bold]{label}[/bold]: {escape(str(value))}", highlight=False)

    if payload["project_root"] is not None:
        line(
            "Repository",
            f"{payload['repo'] or 'no remote'} ({payload['project_root']})",
        )
        issue = f"#{payload['issue']}" if payload["issue"] else "none"
        line("Issue", f"{issue}, stage {payload['stage'] or 'none'}")
        tree = {True: "clean", False: "uncommitted changes"}.get(
            payload["clean"], "unknown"
        )
        line("Branch", f"{payload['branch'] or 'detached'}, {tree}")
        line(
            "Tests",
            f"{payload['test_command'] or 'unknown'} ({payload['tests']['state']})",
        )
        for name, content in payload["plan"].items():
            line(f"Plan, {name}", content)
        line("Next", payload["next_command"] or "ask the person")
    for note in payload["notes"]:
        console.print(f"  [dim]{escape(note)}[/dim]")
    for blocker in payload["blockers"]:
        console.print(f"[red]Blocked[/red]: {escape(blocker)}")
