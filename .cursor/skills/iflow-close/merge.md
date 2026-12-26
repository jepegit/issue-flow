# Close step 8a — merge the PR (`yolo` token)

Never `--delete-branch`; branch deletion stays in `/iflow-cleanup`.

1. If the user passed `draft`, **skip the merge** and say so.
2. **Gate.** Run `issue-flow agent pr-ready <number> --repo <owner/repo> --yolo --watch --json` from the issue worktree. For an issue on the non-yolo lane of `/iflow-run cycle`, pass `--hands-off` in place of `--yolo` (same checks, no size limit). It waits up to **15 minutes** (`checks_watch_minutes`) and exits 0 only when all of these hold: the tests passed on exactly the code in the PR, no check is failing or pending, GitHub allows the merge, and (`--yolo`) the change is within `yolo_max_files` / `yolo_max_lines`.
3. **`ready`** → `gh pr merge <number> --repo <owner/repo> --squash --match-head-commit <head>`, with `head` from the gate's output. When it reports `ci: none`, say in the report that only local tests back this merge. Mention any `unplanned_files`.
4. **Already merged** (`merged`: someone landed it while checks ran) → success. Continue with step 9.
5. **Stale or missing evidence** → commit, ignore, or remove leftover files in `git status`, run `issue-flow agent verify --json`, then the gate **once** more.
6. **Conflicted** (`CONFLICTING` / `DIRTY`): re-run `issue-flow agent sync-branch --json` (see `sync.md`). If it resolved the conflict, run `issue-flow agent verify --json`, `git push --force-with-lease`, and repeat the gate **once**.
7. **Anything else** (red checks, still pending when the time is up, change too large, merge refused) → stop hands-off behaviour, leave the PR open, and report the gate's `notes` with the failing check links. Never `--admin`, never `--auto`, never skip checks: without branch protection `--auto` merges at once.

## After the merge (step 9 with `yolo`)

Pull the default branch from **home** (not the issue worktree). Then:

- **Planned release tag** (tag-derived version strategy only): if step 2 planned a tag, create it on the merge commit with `git tag <planned>` and `git push origin <planned>`.
- **Publish label release**: if step 2 recorded a publish label or planned version, run `gh release create "v<version>" --generate-notes` with the version that landed on default. Skip when the release already exists.

The user runs `/iflow-cleanup` afterwards.
