# Run — direct (`/iflow-run direct`)

Finish one issue without a plan file, open the PR, and stop. The invocation is the authorization, whether or not `hands_off` is on: there is no second confirm and no plan Accept.

## Before you start

- **Issue.** Use the number you were given, else `issue` from the brief. Stop when it is missing, or when `issue<N>_*` already lives under `02-partly-solved-issues/` or `03-solved-issues/` (re-open it with `/iflow-pick <N>`).
- **Branch.** On the default branch, run `issue-flow agent worktree-add <N> --slug <slug> -C <home> --json` and continue in its `path`. Uncommitted files stay behind in home: name them, and stop only when they look like part of this issue. Stop on another issue's branch.
- **Baseline.** `issue-flow agent verify --json` exits 0. Stop when it fails for a reason the issue does not describe.
- **Issue text.** When `issue<N>_original.md` is missing, follow `capture.md` in the `iflow-pick` skill, with the new worktree (not home) as `<project_root>`.

## Work

- Write the acceptance criteria in `issue<N>_status.md` first, with `- [ ] Done`, and record decisions there as you go. Skip `issue<N>_plan.md`.
- Read the design note under `.issueflows/04-designs-and-guides/` that matches the area. When `graphify-out/graph.json` exists, use `graphify query` before a broad search, and run `issue-flow graphify -C <project_root>` after code edits; if graphify fails, say so once and continue.
- Implement until each criterion has a result and `issue-flow agent verify --json` exits 0 (the essential suite and every test file this issue changed).
- Add a row to `.issueflows/04-designs-and-guides/test-registry.md` for each test you added (`@pytest.mark.essential` or unmarked).
- **Close** with `/iflow-close stay`: `Changelog` trailers, no edit to `HISTORY.md`, `issue-flow agent sync-branch --json`, push, and a PR with `Closes #<N>`. Merging and `/iflow-cleanup` wait for the user.

## Stop and report

- `verify` returns a `handoff` file: two failed runs of one step. Add what you tried to it; a new session continues from it.
- The tests or `issue-flow agent sync-branch` fail and the cause is outside this issue, or a conflict in product code remains.
- The issue leaves out a decision that changes the result, or needs a risky change it does not name: a public interface or data format change, a new dependency, a deletion, or security-related code.
- A step would delete a branch, rewrite the default branch, or force-push outside `/iflow-close`'s sync.
- The work is several independent deliverables. Name `/iflow-issue epic` or `/iflow-issue split`.

End with the PR URL, that it is open, and that the issue branch is still checked out.
