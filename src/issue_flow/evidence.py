"""Record which code the last ``issue-flow agent verify`` run tested.

The record holds a hash of the code, so it goes stale by itself when the code
changes. Committing, or moving issue tracking files, does not change the hash.

The file lives in the worktree's own git folder. A tracked file would have to be
committed after the tests ran, and would clutter every pull request.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from issue_flow import gitutils

EVIDENCE_FILE = "issue-flow/evidence.json"

# Files that test runs commonly leave behind. They are not code, so a project that
# does not gitignore them must not fail the gate because of them.
TEST_ARTIFACTS = (
    ":(glob)**/__pycache__/**",
    ":(glob)**/.pytest_cache/**",
    ":(glob)**/.coverage",
    ":(glob)**/coverage.xml",
    ":(glob)**/htmlcov/**",
)

FRESH = "fresh"
STALE = "stale"
FAILED = "failed"
MISSING = "missing"


@dataclass
class EvidenceCheck:
    """Whether recorded evidence covers a given version of the code."""

    state: str
    reason: str
    record: dict[str, Any] | None = None

    @property
    def ok(self) -> bool:
        return self.state == FRESH


def _git_path(cwd: Path, name: str) -> Path | None:
    """Path of ``name`` inside this worktree's git folder."""
    out = gitutils._stdout([gitutils.GIT, "rev-parse", "--git-path", name], cwd)
    if not out:
        return None
    path = Path(out)
    return path if path.is_absolute() else cwd.resolve() / path


def code_hash(cwd: Path, *, ignore: list[str], ref: str | None = None) -> str | None:
    """Hash of the code: the working tree, or the commit ``ref`` when given.

    The working tree includes uncommitted and untracked (not ignored) files.
    ``ignore`` lists repo-relative folders that are not code. Works on a
    temporary index and object store, so the repository is left untouched.
    Returns ``None`` when git cannot compute it.
    """
    root = gitutils.repo_root(cwd)
    if root is None:
        return None
    index = _git_path(root, "index")
    objects = _git_path(root, "objects")
    if index is None or objects is None:
        return None
    with tempfile.TemporaryDirectory(prefix="issue-flow-") as tmp:
        temp_index = Path(tmp) / "index"
        temp_objects = Path(tmp) / "objects"
        temp_objects.mkdir()
        if ref is None and index.is_file():
            # Reusing the index keeps `git add` fast. The timestamps must be kept:
            # git compares them to notice an edit made just after the last `git add`.
            shutil.copy2(index, temp_index)
        env = {
            **os.environ,
            "GIT_INDEX_FILE": str(temp_index),
            "GIT_OBJECT_DIRECTORY": str(temp_objects),
            "GIT_ALTERNATE_OBJECT_DIRECTORIES": str(objects),
        }

        def git(*args: str) -> str | None:
            done = subprocess.run(
                [gitutils.GIT, *args],
                cwd=root,
                env=env,
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            return done.stdout.strip() if done.returncode == 0 else None

        load = ("add", "--all") if ref is None else ("read-tree", ref)
        if git(*load) is None:
            return None
        remove = ("rm", "-r", "--cached", "--quiet", "--force", "--ignore-unmatch")
        if git(*remove, "--", *ignore, *TEST_ARTIFACTS) is None:
            return None
        return git("write-tree")


def save(cwd: Path, record: dict[str, Any]) -> bool:
    """Store ``record`` as the latest evidence for this worktree."""
    path = _git_path(cwd, EVIDENCE_FILE)
    if path is None:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return True


def load(cwd: Path) -> dict[str, Any] | None:
    """Latest evidence for this worktree, or ``None``."""
    path = _git_path(cwd, EVIDENCE_FILE)
    if path is None or not path.is_file():
        return None
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return record if isinstance(record, dict) else None


def check(cwd: Path, *, ignore: list[str], ref: str | None = None) -> EvidenceCheck:
    """Compare the latest evidence with the working tree, or with ``ref``."""
    record = load(cwd)
    if record is None:
        return EvidenceCheck(MISSING, "no test evidence; run `issue-flow agent verify`")
    current = code_hash(cwd, ignore=ignore, ref=ref)
    if current is None:
        return EvidenceCheck(MISSING, "could not hash the code with git", record)
    if record.get("code_hash") != current:
        reason = "the code changed since the last test run"
        if ref is not None:
            reason = (
                "the last test run does not match the committed code; commit, ignore "
                "or remove leftover files (see `git status`)"
            )
        return EvidenceCheck(
            STALE, f"{reason}; run `issue-flow agent verify` again", record
        )
    if record.get("passed") is not True:
        return EvidenceCheck(FAILED, "the last test run failed on this code", record)
    return EvidenceCheck(FRESH, "tests passed on exactly this code", record)
