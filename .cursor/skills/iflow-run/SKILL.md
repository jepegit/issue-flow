---
name: iflow-run
description: >-
  Runs issues hands-off under one up-front confirm. Modes: yolo N (one
  small issue), direct N (one issue, no plan gate, PR left open), cycle
  QUEUE (many issues), auto EPIC (an epic stage by stage with review),
  drive N (compose an epic from an issue and run all of it).
disable-model-invocation: true
issue-flow-version: 0.8.0
---

# issue-flow — run hands-off (`/iflow-run`)

Run the normal lifecycle without per-step checkpoints. `yolo`, `cycle`, `auto`, and `drive` ask **once** up front. `direct` treats the invocation as that confirm and skips the plan file. Each mode then stops only when input is strictly necessary. No mode weakens a safeguard to keep moving.

**Invoke:** type `iflow run` in chat, or `/iflow-run` from the slash menu (`iflow-run` also works).

### Start

1. Run `issue-flow agent brief --json`. Add the issue number when you were given one, and `-C <path>` for a named repository. It returns the repository, issue, branch state, test command, plan excerpt, and next step.
2. On exit 1, ask the user about each entry in `blockers`, then stop.
3. If the command is not found, stop and tell the user to install it: `uv tool install issue-flow`.
4. Work in the returned `project_root`, and pass its `repo` as `--repo` to `gh` in every call.

## Pick the mode

The first word after `run` selects the mode. Read **only** that mode's file in this skill folder and follow it. Forward the remaining text verbatim.

| Input | Mode file | Scope |
|---|---|---|
| `yolo [<N>]` or a single issue number | `yolo.md` | One small, low-risk issue: capture → plan → build → `close yolo` (PR merged). |
| `direct [<N>]` | `direct.md` | One issue for a capable model: capture, implement, bookkeeping, PR left open. |
| `cycle <spec>`, or several numbers / `label:<L>` / `yolo` / `epic <N> [stage <k>]` | `cycle.md` | A queue of issues, each through the yolo chain. |
| `auto <N>` | `auto.md` | Confirmed epic `<N>`: run each stage as a cycle, review between stages. |
| `drive <N>` | `drive.md` | Issue `<N>` → draft epic → publish → auto every stage → final review. |

With no input, ask which mode (and which issue or queue) the user means.

## Shared rules

- Never run on a dirty tree with unrelated changes, and never start on a failing test baseline.
- Branch deletion and `/iflow-cleanup` wait for the user (except the narrowed `drive` cleanup described in `drive.md`).
- When `issue-flow agent verify` returns a `handoff` file, add what you tried to it and stop. A new session continues from it.
- Stop on the first condition that needs a human: unfixable failure, refused merge, non-fast-forward pull, an ambiguous spec, a yolo issue that is not actually small, or anything outside the confirmed scope.
- `yolo`, `cycle`, `auto`, and `drive` leave the repo clean on the default branch when stopping. `direct` stops on the issue branch with the PR open.
