---
name: iflow-plan
description: >-
  Writes issueN_plan.md: what done means, how to check it, and what is
  still open. Stops for the user's approval when the plan needs it.
disable-model-invocation: true
issue-flow-version: 0.8.0
---

# issue-flow — issue plan (`/iflow-plan`)

Decide what done means for the focus issue, before any source code changes. The only file this step writes is `.issueflows/01-current-issues/issue<N>_plan.md`.

**Invoke:** type `iflow plan` in chat, or `/iflow-plan` from the slash menu (`iflow-plan` also works).

### Start

1. Run `issue-flow agent brief --json`. Add the issue number when you were given one, and `-C <path>` for a named repository. It returns the repository, issue, branch state, test command, plan excerpt, and next step.
2. On exit 1, ask the user about each entry in `blockers`, then stop.
3. If the command is not found, stop and tell the user to install it: `uv tool install issue-flow`.
4. Work in the returned `project_root`, and pass its `repo` as `--repo` to `gh` in every call.

**Refresh the knowledge graph first.** `graphify_gitignored = true`: the graph is not in git, so rebuild it. Run `issue-flow graphify -C <project_root>`. If it fails, report that and continue with grep. Leave `extract` to the user (needs an API key).

## Steps

1. **Read.** Open `issue<N>_original.md`. If it is missing, stop and suggest `/iflow-pick`. Then read `.issueflows/04-designs-and-guides/this-project.md` and the design docs whose names match the issue.
2. **Find prior art.** Read `.issueflows/00-tools/README.md` and search the code for functions that already do part of the work. If `graphify-out/GRAPH_REPORT.md` exists, skim it first. Reuse them.
3. **Read the code** you expect to change, and its tests. Change nothing.
4. **Grill the approach.** Only when the user says "grill me": follow the [`grill-me`](../grill-me/SKILL.md) skill.
5. **Write the plan** with exactly these sections:

   ```markdown
   ## Goal
   One or two sentences.
   ## Acceptance criteria
   - What must be true, and the command that shows it.
   ## Constraints
   ### Prior art
   - function and module, and how this work uses it. Or "None found".
   ## Files to change
   - path: what changes
   ## Steps
   1. One change. Check: the command to run and the result to expect.
   ## Open questions
   - None
   ```

   When a plan file already exists, ask before you overwrite it.
6. **Check the size.** Several independent deliverables, or a mix of refactoring and new features: propose `/iflow-issue split` (2–5 issues) or `/iflow-issue epic` (stages) and stop.
7. **Stop for approval.** Show the plan and ask for one of: **Accept**, **Revise** (update the file and ask again), **Abort**. Name any risky change: a public interface or data format change, a new dependency, a deletion, or security-related code. Only a confirmed hands-off run skips this stop.
8. **After Accept,** follow the `iflow-build` skill and say that `auto_build` chained the handoff. With `nobuild`, tell the user to run `/iflow-build` later.

