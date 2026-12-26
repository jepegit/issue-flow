"""Stand-in for the GitHub CLI, so an evaluation run never touches GitHub.

``run.py`` installs it as ``gh``. State is one JSON file named by
``EVAL_GH_STATE``: the issue, the pull requests, and a log of every call.
Only the calls the workflow needs are answered; anything else exits 1.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REPO = "eval/fixture"


def option(args: list[str], *names: str) -> str | None:
    """Value of the first of ``names`` in ``args`` (``--x v`` or ``--x=v``)."""
    for index, arg in enumerate(args):
        for name in names:
            if arg == name and index + 1 < len(args):
                return args[index + 1]
            if arg.startswith(f"{name}="):
                return arg.split("=", 1)[1]
    return None


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True).stdout.strip()


def emit(args: list[str], data: object, text: str) -> int:
    """Print ``data`` as JSON when ``--json`` was given, else ``text``."""
    fields = option(args, "--json")
    query = option(args, "-q", "--jq")
    if fields is None:
        print(text)
        return 0
    if query:
        value = data
        for key in query.strip(".").split("."):
            value = value.get(key, "") if isinstance(value, dict) else ""
        print(value if isinstance(value, str) else json.dumps(value))
        return 0
    wanted = fields.split(",")
    if isinstance(data, list):
        print(json.dumps([{k: row.get(k) for k in wanted} for row in data]))
    elif isinstance(data, dict):
        print(json.dumps({k: data.get(k) for k in wanted}))
    return 0


def issue(args: list[str], state: dict) -> int:
    data = state["issue"]
    if args[0] == "view":
        if args[1].rsplit("/", 1)[-1].lstrip("#") != str(data["number"]):
            print("issue not found", file=sys.stderr)
            return 1
        return emit(args, data, f"{data['title']}\n\n{data['body']}")
    if args[0] == "list":
        return emit(args, [data], f"#{data['number']}  {data['title']}")
    return 0 if args[0] in {"comment", "edit"} else 1


def pull_request(args: list[str], state: dict) -> int:
    prs = state["prs"]
    action = args[0]
    if action == "create":
        body_file = option(args, "--body-file", "-F")
        if body_file:
            stdin = body_file == "-"
            body = sys.stdin.read() if stdin else Path(body_file).read_text()
        else:
            body = option(args, "--body", "-b") or ""
        number = 100 + len(prs)
        url = f"https://github.com/{REPO}/pull/{number}"
        head = option(args, "--head", "-H") or git("branch", "--show-current")
        prs.append(
            {
                "number": number,
                "url": url,
                "title": option(args, "--title", "-t") or "",
                "body": body,
                "headRefName": head,
                "headRefOid": git("rev-parse", head),
                "baseRefName": option(args, "--base", "-B") or "main",
                "state": "OPEN",
                "isDraft": "--draft" in args or "-d" in args,
                "mergeable": "MERGEABLE",
                "mergeStateStatus": "CLEAN",
                "reviewDecision": "",
                "statusCheckRollup": [],
                "files": [],
            }
        )
        print(url)
        return 0
    if action == "list":
        head = option(args, "--head", "-H")
        rows = [pr for pr in prs if head in (None, pr["headRefName"])]
        return emit(args, rows, "\n".join(pr["url"] for pr in rows))
    if not prs:
        print("no pull requests found", file=sys.stderr)
        return 1
    pr = prs[-1]
    if action == "view":
        return emit(args, pr, f"{pr['title']}\n{pr['url']}")
    if action == "ready":
        pr["isDraft"] = False
        return 0
    if action == "edit":
        pr["body"] = option(args, "--body", "-b") or pr["body"]
        return 0
    if action == "merge":
        pr["state"] = "MERGED"
        return 0
    if action == "checks":
        print("no checks reported")
        return 1
    return 0 if action == "comment" else 1


def main(args: list[str]) -> int:
    path = Path(os.environ["EVAL_GH_STATE"])
    state = json.loads(path.read_text())
    state["calls"].append(args)
    group = args[0] if args else ""
    if group == "issue" and len(args) > 1:
        code = issue(args[1:], state)
    elif group == "pr" and len(args) > 1:
        code = pull_request(args[1:], state)
    elif group == "repo":
        data = {
            "nameWithOwner": REPO,
            "defaultBranchRef": {"name": "main"},
            "url": f"https://github.com/{REPO}",
        }
        code = emit(args, data, REPO)
    elif group in {"auth", "--version"}:
        print("gh version 2.0.0 (evaluation)")
        code = 0
    elif args[:2] == ["label", "list"]:
        code = emit(args, [], "")
    else:
        print(f"not available in this evaluation: gh {' '.join(args)}", file=sys.stderr)
        code = 1
    path.write_text(json.dumps(state, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
