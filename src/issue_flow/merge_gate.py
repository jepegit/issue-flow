"""Extra conditions for merging a pull request without a person.

``issue-flow agent pr-ready`` asks GitHub whether a PR *can* merge. A repository
without branch protection always says yes, so a hands-off merge also needs what
is checked here: test evidence for the exact code in the PR, a visible answer to
"is there any CI?", and, for ``yolo``, a change that really is small.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path, PurePosixPath

from issue_flow import gitutils

LOCK_FILES = frozenset(
    {
        "Cargo.lock",
        "package-lock.json",
        "pnpm-lock.yaml",
        "poetry.lock",
        "uv.lock",
        "yarn.lock",
    }
)
# CI services that report to a PR but are configured outside .github/workflows.
_OTHER_CI_FILES = (".circleci/config.yml", "azure-pipelines.yml", ".travis.yml")

_FILES_HEADING_RE = re.compile(
    r"^#{2,}\s+Files to touch\b.*?$(.*?)(?=^#{1,3}\s|\Z)",
    re.MULTILINE | re.DOTALL | re.IGNORECASE,
)
_CODE_SPAN_RE = re.compile(r"`([^`\s]+)`")


@dataclass
class DiffSize:
    """Size of a branch, without tracking files and lock files."""

    files: list[str]
    lines: int


def expects_pr_checks(repo_root: Path) -> bool:
    """True when the repository has CI that should report on a pull request.

    A text check, not a YAML parse: a workflow counts when it mentions
    ``pull_request``, or ``push`` without a branch filter.
    """
    if any((repo_root / name).is_file() for name in _OTHER_CI_FILES):
        return True
    for path in sorted((repo_root / ".github" / "workflows").glob("*.y*ml")):
        text = path.read_text(encoding="utf-8", errors="replace")
        if "pull_request" in text:
            return True
        if re.search(r"\bpush\b", text) and not re.search(r"\b(branches|tags):", text):
            return True
    return False


def measure_diff(cwd: Path, base_ref: str, *, ignore: list[str]) -> DiffSize | None:
    """Size of ``base_ref...HEAD``; ``ignore`` lists folders that do not count."""
    stats = gitutils.diff_numstat(cwd, base_ref)
    if stats is None:
        return None
    counted = {
        path: lines
        for path, lines in stats.items()
        if PurePosixPath(path).name not in LOCK_FILES
        and not any(path.startswith(f"{folder}/") for folder in ignore)
    }
    return DiffSize(files=sorted(counted), lines=sum(counted.values()))


def size_problems(size: DiffSize, *, max_files: int, max_lines: int) -> list[str]:
    """Reasons the change is too large for ``yolo`` (a limit of 0 is off)."""
    problems = []
    if max_files and len(size.files) > max_files:
        problems.append(
            f"changes {len(size.files)} files; yolo_max_files is {max_files}"
        )
    if max_lines and size.lines > max_lines:
        problems.append(f"changes {size.lines} lines; yolo_max_lines is {max_lines}")
    return problems


def planned_paths(plan_text: str) -> list[str]:
    """Paths and patterns in backticks under the plan's "Files to touch" heading."""
    section = _FILES_HEADING_RE.search(plan_text)
    if section is None:
        return []
    spans = _CODE_SPAN_RE.findall(section.group(1))
    return [span for span in spans if "/" in span or "." in span]


def unplanned_files(files: list[str], planned: list[str]) -> list[str]:
    """Files that match no planned path, folder, or pattern."""

    def is_planned(path: str) -> bool:
        return any(
            path == plan
            or path.startswith(plan.rstrip("/") + "/")
            or fnmatch(path, plan)
            for plan in planned
        )

    return [path for path in files if not is_planned(path)]
