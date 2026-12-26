"""Hand a stuck step to a fresh session, behind ``issue-flow agent verify``.

After two failed runs of the same test step, more attempts in the same session
mostly repeat the same mistake. ``verify`` then writes ``issue<N>_handoff.md`` with
the evidence, the agent adds what it tried, and a new session starts from that file
instead of the old conversation.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

MAX_FAILURES = 2
OPEN = "State: open"
RESOLVED = "State: resolved"

_EVIDENCE_START = "<!-- evidence: written by `issue-flow agent verify` -->"
_EVIDENCE_END = "<!-- end of evidence -->"
_EVIDENCE_RE = re.compile(
    re.escape(_EVIDENCE_START) + ".*?" + re.escape(_EVIDENCE_END), re.DOTALL
)
_TEMPLATE = f"""# Issue #{{number}}: handoff

{OPEN}

{{evidence}}

## What was tried

- _Each attempt: what you changed, and what happened._

## What to do next

- _Your best explanation of the cause, and what you would check first._
"""


def handoff_path(current_dir: Path, number: int) -> Path:
    return current_dir / f"issue{number}_handoff.md"


def count_failures(
    previous: dict[str, Any] | None,
    *,
    step: str,
    code_hash: str | None,
    branch: str | None,
) -> int:
    """Failed runs of ``step`` in a row, counting this one.

    Running the same code again is not a new attempt. The count starts again after
    a pass, on another branch or step, and once a handoff was written.
    """
    if (
        previous is None
        or previous.get("passed") is not False
        or previous.get("branch") != branch
        or previous.get("failed_step") != step
    ):
        return 1
    failures = int(previous.get("failures", 0))
    return failures if previous.get("failed_hash") == code_hash else failures + 1


def carried_failure(
    previous: dict[str, Any] | None, *, branch: str | None
) -> dict[str, Any]:
    """Last failure to keep after a run that neither passed nor failed a step."""
    if (
        previous is None
        or previous.get("passed") is not False
        or previous.get("branch") != branch
    ):
        return {"failed_step": None, "failed_hash": None, "failures": 0}
    return {
        "failed_step": previous.get("failed_step"),
        "failed_hash": previous.get("failed_hash"),
        "failures": int(previous.get("failures", 0)),
    }


def write(
    path: Path,
    *,
    number: int,
    step: dict[str, Any],
    branch: str | None,
    commit: str | None,
    changed: list[str],
) -> None:
    """Create the handoff, or refresh its evidence and keep the agent's notes."""
    counts = ", ".join(f"{n} {name}" for name, n in step["counts"].items())
    evidence = "\n".join(
        [
            _EVIDENCE_START,
            "## Evidence",
            "",
            f"- Failed step: {step['label']}: {step['problem']}"
            + (f" ({counts})" if counts else ""),
            f"- Command: `{step['command']}`",
            f"- Branch `{branch}` at commit `{(commit or 'unknown')[:12]}`",
            f"- Uncommitted files: {', '.join(changed) or 'none'}",
            "",
            "~~~~text",
            step["output_tail"],
            "~~~~",
            _EVIDENCE_END,
        ]
    )
    if path.is_file():
        text = path.read_text(encoding="utf-8").replace(RESOLVED, OPEN, 1)
        text, replaced = _EVIDENCE_RE.subn(lambda _match: evidence, text, count=1)
        if not replaced:
            text = f"{text.rstrip()}\n\n{evidence}\n"
    else:
        # Not str.format on the evidence: test output may contain braces.
        text = _TEMPLATE.replace("{number}", str(number)).replace(
            "{evidence}", evidence
        )
    path.write_text(text, encoding="utf-8")


def resolve(path: Path) -> bool:
    """Mark an open handoff as resolved. True when there was one."""
    if not is_open(path):
        return False
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace(OPEN, RESOLVED, 1), encoding="utf-8")
    return True


def is_open(path: Path) -> bool:
    return path.is_file() and OPEN in path.read_text(encoding="utf-8").splitlines()
