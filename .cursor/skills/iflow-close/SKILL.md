---
name: iflow-close
description: >-
  Finishes and lands the focus issue: tests, optional version bump,
  changelog trailers, status update, commit, push, and PR. Modes: yolo (merge
  too), ops (no PR).
disable-model-invocation: true
issue-flow-version: 0.8.0
---

# issue-flow — close (`/iflow-close`)

Land the focus issue as a tested, pushed pull request.

**Invoke:** type `iflow close` in chat, or `/iflow-close` from the slash menu (`iflow-close` also works).

### Start

1. Run `issue-flow agent brief --json`. Add the issue number when you were given one, and `-C <path>` for a named repository. It returns the repository, issue, branch state, test command, plan excerpt, and next step.
2. On exit 1, ask the user about each entry in `blockers`, then stop.
3. If the command is not found, stop and tell the user to install it: `uv tool install issue-flow`.
4. Work in the returned `project_root`, and pass its `repo` as `--repo` to `gh` in every call.

## Input tokens

| Token | Effect |
|---|---|
| `bump` / `patch` / `minor` / `major` / `stable` / `alpha` / `beta` / `rc` / `post` / `dev` | Version bump (step 2). `major` only when the user names it. |
| `nohistory` / `skip history` | No changelog trailers. |
| `log "..."` / `note "..."` | Use this text as the changelog bullet. |
| `stay` / `stay on branch` / `don't switch` | Stay on the issue branch afterwards. |
| `draft` | Draft PR, no merge. |
| `yolo` | Hands-off: no changelog question, merge, switch back, pull. |
| `ops` / `nopr` / `no-pr` | No-PR close: follow `ops.md` **instead of** the steps below. Stop when combined with `yolo` or `draft`. |

Side files are in this skill folder. `ci.md` lists `gh` commands for CI.

## Steps

1. **Test.** With ruff in the project, run `ruff check --fix` and `ruff format` first. Run `issue-flow agent verify --json`. Exit 1 blocks the close; so does `no tests ran`. Only the user can agree to skip a failing test. With `essential_tests` on, it runs `pytest -m essential` plus every test file this branch changed, so an unmarked new test still counts. The full suite belongs on schedule/release CI (see `.issueflows/04-designs-and-guides/essential-tests.md`); add `--full` to run it here. Read the diff for unrelated changes. Record a design decision under `.issueflows/04-designs-and-guides/`.

1a. **Essential tests review.**

### Essential tests review (`essential_tests = true`)

Marker: `@pytest.mark.essential`. Contract:
`.issueflows/04-designs-and-guides/essential-tests.md`. Registry:
`.issueflows/04-designs-and-guides/test-registry.md`.

1. Confirm `[tool.pytest.ini_options]` (or `pytest.ini`) registers marker
   `essential`; if missing, add it (or ask) before marking tests.
2. List tests **added or changed by this issue** only (diff / status). For each:
   recommend mark vs leave unmarked; update the registry row; get confirm before
   editing many files.
3. Leave whole-suite reclassification to `/iflow-status doctor`.

2. **Version bump.** When one was requested or the issue has a `publish` label, follow `version.md` before the commit.

3. **Changelog trailers.** Unless `nohistory`, follow `changelog.md`. **Never edit or stage `HISTORY.md` on the issue branch**: the trailers `Changelog`, `Changelog-Date`, and `Changelog-Id` carry the bullet.

4. **Issue tracking.** Update `issue<N>_status.md`. Tick `- [x] Done` only when the issue is fully resolved **and** `issue-flow agent verify --check --json` exits 0 (on `stale`, run the tests again). Move the `issue<N>_*` files to `.issueflows/03-solved-issues/` when done, else to `.issueflows/02-partly-solved-issues/`.

5. **Commit.** Run `git status`. When a change does not belong to this issue, name it and ask whether to include it. Stage files by name. Say in full sentences what changed and why.

6. **Sync.** Run `issue-flow agent sync-branch --json`. On exit 1, report its `notes` and **stop**. Then run `issue-flow agent verify --check --json`; when it reports `stale`, run the tests again and stop if they fail. `sync.md` covers stacked branches.

7. **Push** to `origin`. With `needs_force_push: true`, use `git push --force-with-lease`, on the issue branch only.

8. **Pull request.** Pass `--repo <owner/repo>` to every call.
   - Run `gh pr list --repo <owner/repo> --head <branch> --state open --json number,url,isDraft`. Update an open PR instead of creating a second one.
   - Else `gh pr create` (`--draft` with `draft`): what changed, how to test it, `Closes #N`. Pass multi-line text as a file: `--body-file <path>` for `gh`, `-F <path>` for `git commit` (Bash heredocs fail in Windows PowerShell).
   - When the PR is a draft without the `draft` token, run `gh pr ready <number> --repo <owner/repo>`.
   - Report one `gh pr checks <number> --repo <owner/repo>` snapshot. The user can wait with `issue-flow agent pr-ready <number> --watch`.

8a. **Merge (`yolo` only).** Follow `merge.md`. Otherwise merging is the user's decision.

9. **Switch back.** Unless `stay`, run `issue-flow agent switchback --json`. It switches to the default branch and runs `git pull --ff-only`; in a linked worktree, pull with `-C <home>`. On exit 1, report its notes and the `action` from `issue-flow agent default-sync --json`, and stop.

9a. **Remove the issue worktree** after a `yolo` merge, when its tree is clean: from home, `issue-flow agent worktree-remove <N> -C <home> --json`. Keep the branch.

10. **Report** the commit, PR URL, check results, merge result, and final branch. Remind the user to run `/iflow-cleanup` once the PR has merged. When `epic_session.md` exists, name `/iflow` for the next epic issue.

## Limits

- Never `gh pr merge --admin`, never skip CI, and never force-push the default branch.
- Only `sync-branch` resolves conflicts, and only in bookkeeping files. Any other conflict stops the close.
