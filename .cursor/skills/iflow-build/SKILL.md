---
name: iflow-build
description: >-
  Implements the plan for the focus issue and shows evidence that each
  acceptance criterion holds.
disable-model-invocation: true
issue-flow-version: 0.9.0
---

# issue-flow — issue build (`/iflow-build`)

Implement the plan for the focus issue. The result is code whose tests pass and a status file that says what is done.

**Invoke:** type `iflow build` in chat, or `/iflow-build` from the slash menu (`iflow-build` also works).

### Start

1. Run `issue-flow agent brief --json`. Add the issue number when you were given one, and `-C <path>` for a named repository. It returns the repository, issue, branch state, test command, plan excerpt, and next step.
2. On exit 1, ask the user about each entry in `blockers`, then stop.
3. If the command is not found, stop and tell the user to install it: `uv tool install issue-flow`.
4. Work in the returned `project_root`, and pass its `repo` as `--repo` to `gh` in every call.

## Steps

1. **Check the plan.** Read `issue<N>_plan.md` and the design docs in `.issueflows/04-designs-and-guides/` that match it. If it is missing, ask the user to choose: run `/iflow-plan` now, go on without a plan (note it in the status file), or stop.
2. **Check the branch.** The brief gives `on_default_branch`, `clean`, and `stale_branch`. On the default branch, propose `git switch -c <N>-<slug>` and ask. On a stale branch, warn and ask. When uncommitted files do not belong to this issue, name them and leave them alone.
3. **Sweep stale current issues.** Run `issue-flow agent sweep --except <N>`. Expect a list of moved files, or none. This is the only folder move in this step.
4. **Create the status file** `.issueflows/01-current-issues/issue<N>_status.md` when missing: `- [ ] Done`, **What's done**, **Remaining work**.
5. **Do one step of the plan.** Read **`### Prior art`** first and reuse what it lists. Keep the change small and match the code around it. Before you write a helper script, check `.issueflows/00-tools/README.md`; add a reusable one there.
6. **Run that step's check** from the plan and compare with the expected result. Run it for real: reading the code is not a check. Fix the cause of a failure, not the test, unless the issue shows that the test is wrong.
7. **Update the status file:** move the step to **What's done**. Repeat 5 to 7 until no plan step is left.
8. **Run all tests:** `issue-flow agent verify --json`. Expect exit 0. If it fails, read the output, fix the cause, and run it again. When the result names a `handoff` file, stop trying: fill in **What was tried** and **What to do next** in that file, and tell the user to start a new session (a stronger model may help) with `/iflow-build`.
9. **Compare with the acceptance criteria.** For each one, write the command you ran and its result in the status file. A criterion without a result is remaining work.

Stop and ask when the plan is wrong, or when the work needs a risky change it does not name: a public interface or data format change, a new dependency, a deletion, or security-related code.

## Project conventions

- **Ruff,** when the project uses it: `ruff check --fix` and `ruff format` on what you changed, through the runner.
- **Knowledge graph (optional).** If `graphify-out/GRAPH_REPORT.md` exists, skim it before grepping. After a large structural change, *suggest* `/iflow-status graph` for the user to run.
- **Early PR tokens:** `early` / `pr` open a draft PR during the build, `noearly` does not; `early_pr` is currently **False**. When on, follow `early.md` in this skill folder after the first push.

## Hand off

When the evidence is complete, tell the user to run `/iflow-close`.

Report what changed, the evidence, and what remains. `/iflow-pause` parks unfinished work. Plan changes go through `/iflow-plan`, and `*_original.md` stays as it is.
