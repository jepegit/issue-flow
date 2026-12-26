"""Run the project's tests as the local gate behind ``issue-flow agent verify``.

With ``essential_tests`` on, the gate is the essential suite **plus** every test
file the branch changed. Running the essential marker alone would silently
deselect a new, unmarked test, so a failing test could be closed as done.
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from issue_flow import gitutils

# pytest's exit code when nothing was collected or everything was deselected.
PYTEST_NO_TESTS = 5
OUTPUT_TAIL_LINES = 40

_COUNT_RE = re.compile(
    r"(\d+) (passed|failed|errors?|skipped|deselected|xfailed|xpassed)\b"
)
_SUMMARY_RE = re.compile(r"\bin \d+(?:\.\d+)?s\b")


@dataclass
class TestStep:
    """One test command and why it is part of the gate."""

    __test__ = False  # not a pytest class

    label: str
    argv: list[str]


@dataclass
class StepResult:
    """Outcome of one :class:`TestStep`."""

    label: str
    command: str
    exit_code: int
    seconds: float
    counts: dict[str, int] = field(default_factory=dict)
    problem: str | None = None
    output_tail: str = ""

    @property
    def ok(self) -> bool:
        return self.problem is None


def detect_test_command(project_root: Path, configured: str) -> list[str] | None:
    """The project's test command, or ``None`` when it cannot be detected."""
    if configured:
        return shlex.split(configured, posix=os.name != "nt")
    if (project_root / "poetry.lock").is_file() and not (
        project_root / "uv.lock"
    ).is_file():
        return ["poetry", "run", "pytest"]
    if (project_root / "pyproject.toml").is_file():
        return ["uv", "run", "pytest"]
    return None


def is_pytest_command(argv: list[str]) -> bool:
    """True when ``argv`` runs pytest, so pytest arguments can be appended."""
    return any(Path(arg).stem in {"pytest", "py.test"} for arg in argv)


def _is_test_path(path: str) -> bool:
    name = PurePosixPath(path).name
    return name.endswith(".py") and (
        name.startswith("test_") or name.endswith("_test.py") or name == "conftest.py"
    )


def changed_test_targets(project_root: Path, base_ref: str) -> list[str] | None:
    """Pytest targets for the tests changed since the branch left ``base_ref``.

    Includes uncommitted and untracked files. A changed ``conftest.py`` selects
    its whole folder. Returns ``None`` when the change cannot be determined.
    """
    paths = gitutils.changed_paths_since(project_root, base_ref)
    if paths is None:
        return None
    targets: set[str] = set()
    for path in paths:
        if not _is_test_path(path) or not (project_root / path).is_file():
            continue
        pure = PurePosixPath(path)
        targets.add(str(pure.parent) if pure.name == "conftest.py" else path)
    return sorted(targets)


def plan_steps(
    argv: list[str],
    *,
    essential_marker: str | None,
    changed_targets: list[str] | None,
) -> list[TestStep]:
    """Decide what to run.

    ``essential_marker=None`` means the essential suite is off. The full suite
    also runs when the command is not pytest, or when the changed tests are
    unknown (``changed_targets=None``).
    """
    if (
        essential_marker is None
        or changed_targets is None
        or not is_pytest_command(argv)
    ):
        return [TestStep("full suite", argv)]
    steps = [TestStep("essential tests", [*argv, "-m", essential_marker])]
    if changed_targets:
        steps.append(TestStep("changed tests", [*argv, *changed_targets]))
    return steps


def parse_counts(output: str) -> dict[str, int]:
    """Test counts from pytest's last summary line (empty when there is none)."""
    for line in reversed(output.splitlines()):
        found = _COUNT_RE.findall(line)
        if found and _SUMMARY_RE.search(line):
            return {
                ("errors" if name == "error" else name): int(count)
                for count, name in found
            }
    return {}


def run_step(step: TestStep, project_root: Path) -> StepResult:
    """Run one step and explain any failure."""
    command = shlex.join(step.argv)
    executable = shutil.which(step.argv[0])
    if executable is None:
        return StepResult(
            step.label,
            command,
            exit_code=127,
            seconds=0.0,
            problem=f"{step.argv[0]} is not on PATH",
        )
    started = time.monotonic()
    done = subprocess.run(
        [executable, *step.argv[1:]],
        cwd=project_root,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    problem = None
    if done.returncode == PYTEST_NO_TESTS and is_pytest_command(step.argv):
        problem = (
            "no tests ran (pytest exit code 5): nothing was collected, or every "
            "test was deselected"
        )
    elif done.returncode != 0:
        problem = f"exit code {done.returncode}"
    return StepResult(
        step.label,
        command,
        exit_code=done.returncode,
        seconds=round(time.monotonic() - started, 2),
        counts=parse_counts(done.stdout),
        problem=problem,
        output_tail="\n".join(done.stdout.splitlines()[-OUTPUT_TAIL_LINES:]),
    )


def run_steps(steps: list[TestStep], project_root: Path) -> list[StepResult]:
    """Run ``steps`` in order, stopping at the first failure."""
    results: list[StepResult] = []
    for step in steps:
        results.append(run_step(step, project_root))
        if not results[-1].ok:
            break
    return results
