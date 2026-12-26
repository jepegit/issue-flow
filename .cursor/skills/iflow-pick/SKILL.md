---
name: iflow-pick
description: >-
  Front door: chooses the next issue (or takes issue N directly), creates
  the issue branch or worktree, and captures the issue locally as
  issueN_original.md.
disable-model-invocation: true
issue-flow-version: 0.9.0
---

# issue-flow — pick and capture (`/iflow-pick`)

Help the user **choose what to work on next**, create the branch, and capture the issue under `.issueflows/01-current-issues/`.

**Invoke:** type `iflow pick` in chat, or `/iflow-pick` from the slash menu (`iflow-pick` also works).

### Start

1. Run `issue-flow agent brief --json`. Add the issue number when you were given one, and `-C <path>` for a named repository. It returns the repository, issue, branch state, test command, plan excerpt, and next step.
2. On exit 1, ask the user about each entry in `blockers`, then stop.
3. If the command is not found, stop and tell the user to install it: `uv tool install issue-flow`.
4. Work in the returned `project_root`, and pass its `repo` as `--repo` to `gh` in every call.

## Input

- **(nothing)** — survey candidates and ask which to pick.
- **`<N>`, a URL, or `owner/repo#N`** — the issue is chosen: skip Phase 1. On its own branch with nothing captured yet, only capture (Phase 2, step 3).
- **`capture [<N>]`** — follow `capture.md` in this skill folder and stop. No branch, no hand-off.
- **`fix`** — create a **new** general-fixes issue and use it.
- **`label:<L>`** — only open issues with label `<L>`; stop when there are none. For a batch, use `/iflow-run cycle label:<L>`.
- **a hint** (milestone, topic) — affects the ranking only.
- **`noplan`** — skip the `auto_plan` chain once.

## Phase 1 — choose the issue

1. **Collect candidates,** in this order: parked groups in `.issueflows/02-partly-solved-issues/`; `next_candidates` from `issue-flow agent epic-status <N> --json` for an active plan in `.issueflows/05-epics/`; then `gh issue list --state open --json number,title,labels,milestone,updatedAt` (`--label <L>` when filtering), without issues already tracked here.
2. **Show 3 to 7** (number, title, labels, milestone, epic) and **ask the user to choose**, even when there is only one.
3. **`fix` only:** confirm title and body, then `gh issue create --body-file <path>`.
4. **Too large for one PR?** Mention `/iflow-issue split` or `/iflow-issue epic`. The default is the whole issue.

5. **`ops` label:** ask in the same question about the no-PR ops lane (`close ops`). On yes, run Phase 2, then `ops.md` in the `iflow-close` skill instead of Phase 3. With both labels, **ops wins**; say so.

6. **`yolo` label** (and not ops): ask in the same question about a hands-off `iflow-run yolo` run (`capture → plan → build → close yolo`). On yes, run Phase 2, then `yolo.md` in the `iflow-run` skill instead of Phase 3. This yes counts as its confirm.

## Phase 2 — create the branch

1. **Uncommitted files** (`clean`, `dirty_paths`, `issueflows_only` in the brief). Clean: go on. Only `.issueflows/` files: recommend committing exactly those (`chore: doctor housekeeping`, no push). Any other file: **stop**, list it, and ask: commit, stash, or abort.
2. **Branch** `<N>-<short-slug>`; confirm a slug that is not obvious. An ops run may stay on the default branch.
   
   **Worktree-first start (default).** `inplace` / `no worktree` uses `git switch -c <N>-<slug>` instead.

   1. Home stays on the default branch. Run `git fetch --prune`, then `issue-flow agent default-sync --json -C <home>`. On `even` or `ff_only`, `git pull --ff-only`; otherwise print the classification. Starting work proceeds whether or not home is ff-able.
   2. Run `issue-flow agent worktree-add <N> --slug <slug> -C <home> --json`. It branches from `origin/<default>`. On error, **stop and ask** before any inplace fallback.
   3. Tell the user the returned `path` and continue there. Pass `-C <path>` to later commands.

3. **Capture:** read `capture.md` in this skill folder and follow it. When the issue has comments, read `comments.md` too.

## Phase 3 — hand off

**Chain into `/iflow-plan`** (`auto_plan = true`): follow the `iflow-plan` skill and say that `auto_plan` chained the handoff. `noplan` asks instead.

## Limits

- Get a yes before you create a GitHub issue or a branch. A number the user gave counts as the yes for its branch.
- No force-push and no branch deletes here.
