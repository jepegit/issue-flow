# Build — early pull request

Open a draft PR after the first push, so that others can follow the work.

1. The branch must look like `<N>-<slug>` and be pushed to `origin`.
2. Run `gh pr list --repo <owner/repo> --head <branch> --state open --json number,url`. When a PR is open, use it and skip step 3.
3. Run `gh pr create --draft --repo <owner/repo>` with a short description and **`Refs #N`** (`/iflow-close` changes it to `Closes #N`). Pass multi-line text as a file: `--body-file <path>` for `gh`, `-F <path>` for `git commit` (Bash heredocs fail in Windows PowerShell).
4. Record `PR: <url> (#<n>, draft)` in `issue<N>_status.md`. Leave `HISTORY.md` to `/iflow-close`.
