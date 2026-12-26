# Pick — capture an issue locally

Save the GitHub issue under `.issueflows/01-current-issues/`. Create or update only its `*_original.md`, and move other issue groups with `sweep`.

1. **Find the issue.** Use the number, URL, or `owner/repo#N` you were given. Otherwise use the number at the start of the branch name, after the user confirms it. On `main` with no number, stop and ask.
2. **Check the archive.** When `issue<N>_*` is archived in `02-partly-solved-issues/` or `03-solved-issues/`, ask before you re-open it. Ask too before you overwrite an existing `issue<N>_original.md`.
3. **Capture:** `issue-flow agent capture <N> -C <project_root>`. It writes the issue text word for word and prints the comments. `--repo owner/repo` sets the repository, `--force` overwrites. When the CLI is missing, use `gh issue view <N> --repo <owner/repo> --json title,body,url,number,comments` and write `# Issue #<N>: <title>`, `Source: <url>`, and `## Original issue text`.
4. **Summarize the comments,** when there are any: add the `## Comments (curated summary)` section that `comments.md` describes.
5. **Archive other issues:** `issue-flow agent sweep --except <N> -C <project_root>`. Groups with a checked `- [x] Done` go to `03-solved-issues/`, the rest to `02-partly-solved-issues/`.
6. **Report** the file, how many comments you used, and what moved.

