# Issue — create one normal issue (`/iflow-issue`)

Read this to **author and create one well-specified GitHub issue** (a single deliverable), then optionally set up the normal lifecycle (branch + `/iflow-pick` → hand off to `/iflow-plan`).

## Input

- **free text** — seed for the issue title and/or short description (e.g. `iflow issue add dry-run flag to doctor`).
- **epic-anchor mode** — set by the router for `epic <free text>`: title prefixed with `Epic:`, and apply the `epic` label when it exists (`gh label list`). After create, offer to draft the staged plan (`epic.md`) for the new number.
- **(nothing)** — ask for a one-line intent before drafting.

## Instructions

### Phase 1 — draft and create

1. **Preflight.** Detect the default branch (`gh repo view --json defaultBranchRef -q .defaultBranchRef.name`; fall back to `git symbolic-ref --quiet --short refs/remotes/origin/HEAD`, else `main`). Run `git fetch --prune`. Report current branch + clean/dirty tree (`git status --porcelain`).
2. **Parse input.** In epic-anchor mode the text after `epic` is the seed.
3. **Draft title + body.** Propose a title and a body with this light structure (not a full `/iflow-plan`):
   - **Problem / context**
   - **Spec** (what to change)
   - **Acceptance criteria**
   - **Out of scope** (optional; omit the heading when empty)
   Refine with the user until they confirm the text. If the draft is clearly over-large for one PR, **offer** `/iflow-issue split` (flat parent/child) or `/iflow-issue epic` (staged) — do **not** auto-create sub-issues.
4. **Create (confirm first).** Show the final title and body (and, in epic-anchor mode, the planned `epic` label when present). On yes: `gh issue create --repo <owner/repo>` (add `--label epic` only when epic-anchor mode is on **and** `gh label list` shows `epic`). Capture number `N`. Set the chat tab title to `Issue <N> <short title>`. Optional labels/milestones other than the epic-anchor label: only if the user asked for them in this turn.

**Multi-line GitHub text (PowerShell-safe).** Bash `<<'EOF'` heredocs fail in Windows PowerShell (`Missing file specification after redirection operator`). Write the text to a file and pass that file:

- `gh issue create`, `gh issue edit`, and `gh pr create` take `--body-file <path>`.
- `git commit` takes `-F <path>`.

```powershell
@'
line one

line two
'@ | Set-Content -Encoding utf8 body.md
gh issue create --repo owner/repo --title "title" --body-file body.md
```

Bash accepts the same `--body-file` / `-F` flags. Use that pattern for every multi-line body.

### Phase 2 — optional lifecycle setup

5. **Offer branch + init (default path).** Ask whether to start work now. On yes (require a clean tree; if dirty, stop and ask to commit/stash):
   - Slug from the title (kebab-case); branch `<N>-<slug>`. Confirm a non-obvious slug.

**Worktree-first start (default).** `inplace` / `no worktree` uses `git switch -c <N>-<slug>` instead.

1. Home stays on the default branch. Run `git fetch --prune`, then `issue-flow agent default-sync --json -C <home>`. On `even` or `ff_only`, `git pull --ff-only`; otherwise print the classification. Starting work proceeds whether or not home is ff-able.
2. Run `issue-flow agent worktree-add <N> --slug <slug> -C <home> --json`. It branches from `origin/<default>`. On error, **stop and ask** before any inplace fallback.
3. Tell the user the returned `path` and continue there. Pass `-C <path>` to later commands.

   - On a non-default **home** branch → **ask** whether to FF/switch home to default first (required for worktree-add) or use `inplace` from current.
   - Capture `<N>` by following `capture.md` in the `iflow-pick` skill folder, with `-C <worktree>` (or home if `inplace`).
   - **Ask** whether to continue with `/iflow-plan`. Do **not** auto-run it.
6. **Create-only.** If the user declines Phase 2, stop after create. Remind them they can start it later with `/iflow-pick <N>`.

## Constraints

- Never create a GitHub issue or branch without explicit confirmation; show what will be created first.
- GitHub only (`gh`); GitLab is not supported.
- Branch off the detected default (or the current branch when chosen); never force-push or delete branches from this skill.
- Planning (`issue<N>_plan.md`) is `/iflow-plan`'s step.
