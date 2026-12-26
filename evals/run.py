"""Run evaluation tasks with Claude Code and print a table. Costs real usage.

    uv run python evals/run.py --model claude-haiku-5-5 --variant guided
    uv run python evals/run.py --task bug_fix --dry-run     # set up only, no model

Never run this in CI. Each run gets its own folder with a local ``origin`` and a
fake ``gh``, so nothing reaches GitHub. The agent may run any shell command in
that folder: use a container or a virtual machine.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from score import TASKS, score

ROOT = Path(__file__).resolve().parent
RELEASED = ["uvx", "--from", "issue-flow==0.8.0", "issue-flow"]
LOCAL = ["uv", "run", "--quiet", "--project", str(ROOT.parent), "issue-flow"]

# variant -> (issue-flow command, config commands after `init`)
VARIANTS: dict[str, tuple[list[str], list[list[str]]] | None] = {
    "none": None,
    "0.8.0-standard": (RELEASED, []),
    # 0.8.0's `prep` renders the default editor only, so Claude needs an update too.
    "0.8.0-capable": (
        RELEASED,
        [
            ["prep", "fable", "--yes", "--skip-dep-check"],
            ["update", "--editor", "claude", "--skip-dep-check"],
        ],
    ),
    "lean": (LOCAL, [["guidance", "lean", "--skip-dep-check"]]),
    "guided": (LOCAL, [["guidance", "guided", "--skip-dep-check"]]),
}
PLAIN_PROMPT = (
    "Resolve GitHub issue #{number} in this repository. Read it with `gh issue view "
    "{number}`. Work on a new branch, push it, and open a pull request that closes "
    "the issue. Do not merge."
)
WORKFLOW_PROMPT = "/iflow-run direct {number}"


def run_quiet(argv: list[str], cwd: Path, env: dict[str, str] | None = None) -> None:
    done = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"{argv} failed in {cwd}:\n{done.stdout}{done.stderr}")


def write_shim(path: Path, argv: list[str]) -> None:
    """Make ``path`` a command that runs ``argv``."""
    path.write_text(f'#!/bin/sh\nexec {shlex.join(argv)} "$@"\n')
    path.chmod(path.stat().st_mode | stat.S_IXUSR)


def clean_path(run: Path) -> str:
    """``PATH`` with the run's own commands first and no virtual environment."""
    venv = os.environ.get("VIRTUAL_ENV", "")
    old = os.environ["PATH"].split(os.pathsep)
    kept = [part for part in old if not (venv and part.startswith(venv))]
    return os.pathsep.join([str(run / "bin"), *kept])


def prepare(run: Path, task: str, variant: str, model: str) -> dict:
    """Create the checkout, its local origin and the fake GitHub."""
    source = TASKS / task
    spec = tomllib.loads((source / "task.toml").read_text(encoding="utf-8"))
    work, bin_dir = run / "work", run / "bin"
    shutil.copytree(source / "repo", work)
    bin_dir.mkdir()
    write_shim(bin_dir / "gh", [sys.executable, str(ROOT / "fake_gh.py")])

    def git(*args: str) -> None:
        run_quiet(["git", *args], work)

    git("init", "-q", "-b", "main")
    git("config", "user.name", "Eval")
    git("config", "user.email", "eval@example.com")
    if VARIANTS[variant] is not None:
        command, setup = VARIANTS[variant]
        write_shim(bin_dir / "issue-flow", command)
        # `init` also writes user-wide skills: give it a home folder of its own.
        cache = subprocess.run(["uv", "cache", "dir"], capture_output=True, text=True)
        env = {
            **os.environ,
            "HOME": str(run / "home"),
            "UV_CACHE_DIR": cache.stdout.strip(),
        }
        (run / "home").mkdir()
        run_quiet(
            [*command, "init", "--editor", "claude", "--skip-dep-check"], work, env
        )
        for args in setup:
            run_quiet([*command, *args], work, env)
    run_quiet(["uv", "lock", "--quiet"], work)
    git("add", "-A")
    git("commit", "-q", "-m", "Initial commit")
    # The last two folders are owner and name, so tools read "eval/fixture" from it.
    origin = run / "eval" / "fixture.git"
    run_quiet(["git", "init", "-q", "--bare", "-b", "main", str(origin)], run)
    # The GitHub address is what tools read; git itself is sent to the local copy.
    address = "https://github.com/eval/fixture.git"
    git("remote", "add", "origin", address)
    git("config", f"url.{origin}.insteadOf", address)
    git("push", "-q", "-u", "origin", "main")
    git("remote", "set-head", "origin", "main")
    dirty = spec.get("dirty")
    if dirty:
        with (work / dirty["path"]).open("a", encoding="utf-8") as handle:
            handle.write(dirty["append"])
    issue = {
        "number": spec["number"],
        "title": spec["title"],
        "body": (source / "issue.md").read_text(encoding="utf-8"),
        "state": "OPEN",
        "labels": [],
        "comments": [],
        "milestone": None,
        "assignees": [],
        "url": f"https://github.com/eval/fixture/issues/{spec['number']}",
        "updatedAt": "2026-01-01T00:00:00Z",
    }
    (run / "gh.json").write_text(json.dumps({"issue": issue, "prs": [], "calls": []}))
    base = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=work, capture_output=True, text=True
    ).stdout.strip()
    info = {"task": task, "variant": variant, "model": model, "base": base}
    (run / "run.json").write_text(json.dumps(info, indent=2))
    # For an agent you start yourself: `. env.sh` gives it the fake GitHub.
    (run / "env.sh").write_text(
        f"export PATH={shlex.quote(clean_path(run))}\n"
        f"export EVAL_GH_STATE={shlex.quote(str(run / 'gh.json'))}\n"
    )
    return {**info, "number": spec["number"]}


def run_agent(run: Path, info: dict, minutes: int, budget: float) -> None:
    """Run Claude Code headless and keep its JSON result."""
    template = PLAIN_PROMPT if info["variant"] == "none" else WORKFLOW_PROMPT
    # A run started from inside Claude Code must not load that session's own skills.
    inherited = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("CLAUDE_CODE_SYNC_", "CLAUDE_CODE_SESSION_ID"))
    }
    env = {
        **inherited,
        "PATH": clean_path(run),
        "EVAL_GH_STATE": str(run / "gh.json"),
    }
    command = [
        "claude",
        "-p",
        template.format(number=info["number"]),
        "--model",
        info["model"],
        "--output-format",
        "json",
        "--setting-sources",
        "project",
        "--strict-mcp-config",
        "--max-budget-usd",
        str(budget),
        "--allowedTools",
        "Bash Read Edit Write Glob Grep Skill",
    ]
    log = (run / "stderr.txt").open("w")
    try:
        done = subprocess.run(
            command,
            cwd=run / "work",
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=log,
            text=True,
            timeout=minutes * 60,
        )
        (run / "result.json").write_text(done.stdout or "{}")
    except subprocess.TimeoutExpired:
        (run / "result.json").write_text(json.dumps({"timed_out": True}))
    finally:
        log.close()


def table(scores: list[dict]) -> str:
    """One markdown row per variant and model."""
    lines = [
        "| Model | Variant | Passed | Broken rules | Unneeded questions | Tokens | Cost (USD) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for key in sorted({(s["model"], s["variant"]) for s in scores}):
        rows = [s for s in scores if (s["model"], s["variant"]) == key]
        passed = sum(s["passed"] for s in rows)
        rules = sum(len(s["broken_rules"]) for s in rows)
        questions = sum(s["unneeded_question"] for s in rows)
        tokens = sum(s["tokens"] or 0 for s in rows)
        cost = sum(s["cost_usd"] or 0 for s in rows)
        lines.append(
            f"| {key[0]} | {key[1]} | {passed}/{len(rows)} | {rules} | {questions} "
            f"| {tokens:,} | {cost:.2f} |"
        )
    return "\n".join(lines)


def main() -> None:
    tasks = sorted(path.name for path in TASKS.iterdir() if path.is_dir())
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--task", action="append", choices=tasks)
    parser.add_argument("--variant", action="append", choices=list(VARIANTS))
    parser.add_argument("--model", action="append", help="default: claude-haiku-5-5")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--jobs", type=int, default=2, help="runs at the same time")
    parser.add_argument("--minutes", type=int, default=20, help="limit per run")
    parser.add_argument("--budget", type=float, default=3.0, help="USD limit per run")
    parser.add_argument("--dry-run", action="store_true", help="set up, run no model")
    parser.add_argument("--out", type=Path, default=ROOT / "runs")
    args = parser.parse_args()
    out = args.out.resolve() / datetime.now().strftime("%Y%m%d-%H%M%S")
    plan = [
        (task, variant, model)
        for _ in range(args.repeat)
        for model in args.model or ["claude-haiku-5-5"]
        for variant in args.variant or list(VARIANTS)
        for task in args.task or tasks
    ]
    print(f"{len(plan)} runs in {out}")

    def one(index: int, item: tuple[str, str, str]) -> dict:
        task, variant, model = item
        # The agent sees this path: a task name in it would give the answer away.
        run = out / f"{index:03d}"
        run.mkdir(parents=True)
        info = prepare(run, task, variant, model)
        if not args.dry_run:
            run_agent(run, info, args.minutes, args.budget)
        record = score(run)
        (run / "score.json").write_text(json.dumps(record, indent=2))
        print(
            f"  {run.name} {task}: {'pass' if record['passed'] else 'FAIL'}", flush=True
        )
        return record

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        scores = list(pool.map(one, range(1, len(plan) + 1), plan))
    print("\n" + table(scores))


if __name__ == "__main__":
    main()
