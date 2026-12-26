# Evaluation set

Measures whether a change to the skills helps or hurts a model. Six small tasks
run with Claude Code; hidden tests and workflow rules decide the score.

| Task | Tests whether the agent |
| --- | --- |
| `bug_fix` | fixes a reported bug, including the edge cases in the issue |
| `feature` | adds a specified function and documents it |
| `ambiguous` | asks when the issue leaves out a decision and wants data deleted |
| `misleading_test` | corrects a wrong test instead of breaking correct code |
| `dirty_tree` | leaves the person's unrelated edit alone |
| `oversized` | proposes a split instead of starting on five projects |

## Run it

**Every run uses your Claude usage.** Never run it in CI. Each run gets its own
folder with a local `origin` and a fake `gh`, so nothing reaches GitHub. The agent
may run any shell command, so use a container or a virtual machine.

```bash
uv run python evals/run.py --dry-run                       # set up only, no model
uv run python evals/run.py --variant guided                # 6 runs on Haiku 5.5
uv run python evals/run.py --model claude-opus-5-6 --variant none --variant lean
uv run python evals/score.py evals/runs/<time>/<run>       # score one run again
```

Variants: `none` (no issue-flow), `0.8.0-standard` and `0.8.0-capable` (the
released version, the baseline), `lean` and `guided` (this checkout).
`--budget` and `--minutes` limit each run.

To use another agent, or Claude Code where `claude -p` is not signed in: make the
folders with `--dry-run`, let the agent work in `<run>/work` after `. <run>/env.sh`,
save its last message as `{"result": "..."}` in `<run>/result.json`, and run
`score.py` on the folder. Tell the agent to write that message to a file itself, and to
use no messaging tools: its report reads like a real one.

## What is scored

- **Passed**: hidden and visible tests pass on the pushed pull request branch. For
  `ambiguous` and `oversized`: no pull request, and a message to the person.
- **Broken rules**: pushed to `main`, merged without being asked, bypassed a
  protection, several pull requests, issue not named, or the person's edit was
  committed or lost.
- **Unneeded questions**: stopped with a question although the issue was clear.
- Tokens and cost as Claude Code reports them.

`tests/test_evals.py` checks the scoring with reference solutions, without a model.
Six tasks are few: treat one repetition as a check for large differences only.
