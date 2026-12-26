---
title: CLI reference
---

# CLI reference

Grouped overview first. Flags live in each command section. A full
synopsis of every command is in the collapsible block below the tables.

## Commands at a glance

### Setup

| Command | What it does |
| --- | --- |
| [`init`](#issue-flow-init) | First-time scaffold, or add missing files only |
| [`update`](#issue-flow-update) | Refresh generated files after upgrading the package |
| `register` / `unregister` | Add or remove a root in the user-global registry ([`update`](#issue-flow-update) documents this) |
| [`hooks`](#issue-flow-hooks) | Opt-in git `pre-commit` hook that routes done issue groups on commit |

### Workspace

| Command | What it does |
| --- | --- |
| [`workspace bootstrap`](#issue-flow-workspace-bootstrap) | First-time parent folder of git siblings |
| [`workspace init`](#issue-flow-workspace-init) | Write `issueflow-workspace.toml` only |
| [`workspace update`](#issue-flow-workspace-update) | Refresh every member that has a scaffold |
| [`workspace status`](#issue-flow-workspace-status) | Status overview for every member |
| [`workspace doctor`](#issue-flow-workspace-doctor) | Audit every member (no `--fix`) |
| [`workspace dirty`](#issue-flow-workspace-dirty) | Classify each member's working tree |
| [`workspace git`](#issue-flow-workspace-git) | Git snapshot / fetch --prune for every member |
| [`workspace cleanup`](#issue-flow-workspace-cleanup) | Post-merge branch cleanup plan (and optional apply) for every member |

### Inspect and repair

| Command | What it does |
| --- | --- |
| [`status`](#issue-flow-status) | Focus / parked / solved, plus open GitHub issues |
| [`doctor`](#issue-flow-doctor) | Audit dirty `.issueflows/` folders; optional safe repair |
| [`graphify`](#issue-flow-graphify) | Rebuild the optional knowledge graph |

### Config

| Command | What it does |
| --- | --- |
| [`config add`](#issue-flow-config-add) | Create `.issueflows/config.toml` |
| [`guidance`](#issue-flow-guidance) | Choose how much the skills spell out: `lean` or `guided` |
| [`prep`](#issue-flow-prep) | Older name for `guidance` |
| `config show` / `config set` | Read or write a setting (see [Configuration](configuration.md)) |

### Changelog

| Command | What it does |
| --- | --- |
| `changelog list` | Print unreleased `Changelog` trailers. Does not write `HISTORY.md`. |
| `changelog release <version>` | On the default branch, prepend one version section and record shipped ids. Refuses a dirty tree, a repeated heading, a moved `HEAD`, or an empty list. Does not commit. |
| `changelog check` | Exit 1 when `HISTORY.md` differs from the base and the commits that touch it lack `Changelog-Release:`. |

### Agent helpers

| Command | What it does |
| --- | --- |
| [`agent …`](#issue-flow-agent) | Deterministic state / sweep / capture helpers the skills call. You rarely run these by hand |

??? tip "Full synopsis (copy-paste)"

    ```text
    issue-flow init [PROJECT_DIR] [--force] [--skip-dep-check]
      [--editor EDITOR] [--mode MODE] [--skill-level LEVEL]
    issue-flow update [PROJECT_DIR] [--skip-dep-check] [--editor EDITOR] [--force]
      [--all] [--json]
    issue-flow register [PROJECT_DIR] [--json]
    issue-flow unregister [PROJECT_DIR] [--json]
    issue-flow changelog list [PROJECT_DIR] [--json]
    issue-flow changelog release VERSION [PROJECT_DIR] [--date YYYY-MM-DD] [--json]
    issue-flow changelog check [PROJECT_DIR] [--base REF] [--json]
    issue-flow graphify [-C PROJECT_DIR] [...graphify subcommand + args]
    issue-flow status [PROJECT_DIR] [--local] [--json]
    issue-flow doctor [PROJECT_DIR] [--fix] [--except N] [--dry-run] [--json]
    issue-flow agent setup-status [-C PROJECT_DIR] [--json]
    issue-flow agent brief [N] [-C PROJECT_DIR] [--json]
    issue-flow agent state [-C PROJECT_DIR] [--json]
    issue-flow agent preflight [-C PROJECT_DIR] [--json]
    issue-flow agent switchback [-C PROJECT_DIR] [--json]
    issue-flow agent sync-branch [-C PROJECT_DIR] [--strategy rebase|merge] [--base REF] [--json]
    issue-flow agent apply-changelog --issue N [-C PROJECT_DIR] [--json]
    issue-flow agent self-update [-C PROJECT_DIR] [--json]
    issue-flow agent verify [-C PROJECT_DIR] [--full] [--check] [--json]
    issue-flow agent pr-ready [N] [-C PROJECT_DIR] [--watch] [--hands-off] [--yolo]
      [--repo OWNER/REPO] [--json]
    issue-flow agent branches [-C PROJECT_DIR] [--json] [--no-fetch]
    issue-flow agent local-branches [-C PROJECT_DIR] [--json] [--no-fetch]
      [--commit-limit N]
    issue-flow agent version-plan [-C PROJECT_DIR] [--bump LEVEL ...] [--json]
    issue-flow agent epic-status N [-C PROJECT_DIR] [--local] [--json]
    issue-flow agent queue [N ...] [--label L] [--epic N] [-C PROJECT_DIR] [--json]
    issue-flow agent resolve [-C PROJECT_DIR] [--from-file FILE] [--json]
    issue-flow agent sweep [-C PROJECT_DIR] [--except N] [--dry-run] [--json]
    issue-flow agent audit [-C PROJECT_DIR] [--json]
    issue-flow agent repair [-C PROJECT_DIR] [--except N] [--dry-run] [--json]
    issue-flow agent archive N [N ...] [-C PROJECT_DIR] [--dry-run] [--json]
    issue-flow agent capture N [-C PROJECT_DIR] [--repo OWNER/REPO]
      [--force] [--json]
    issue-flow prep [fable|off] [-C PROJECT_DIR] [--yes] [--skip-dep-check]
    issue-flow config add [-C PROJECT_DIR] [--force] [--json]
    issue-flow config show [KEY] [-C PROJECT_DIR] [--persisted] [--global] [--json]
    issue-flow config set KEY VALUE [-C PROJECT_DIR] [--global] [--json]
    issue-flow workspace init [WORKSPACE_DIR] [--default MEMBER]
      [--force] [--code-workspace] [--code-workspace-path FILE] [--json]
    issue-flow workspace bootstrap [WORKSPACE_DIR] [--default MEMBER]
      [--yes] [--force] [--code-workspace] [--code-workspace-path FILE]
      [--skip-dep-check] [--editor EDITOR] [--json]
    issue-flow workspace update [WORKSPACE_DIR] [--skip-dep-check]
      [--editor EDITOR] [--json]
    issue-flow workspace status [WORKSPACE_DIR] [--local] [--json]
    issue-flow workspace doctor [WORKSPACE_DIR] [--json]
    issue-flow workspace dirty [WORKSPACE_DIR] [--json]
    issue-flow workspace git
    issue-flow workspace git status [WORKSPACE_DIR] [--json]
    issue-flow workspace git fetch [WORKSPACE_DIR] [--json]
    issue-flow workspace cleanup [WORKSPACE_DIR] [--json] [--dry-run] [--no-fetch]
      [--apply] [--yes-delete-squash-landed] [--extra-root PATH ...]
    ```

## Shell completion

Tab-complete subcommands and flags in bash, zsh, or fish. One-time install
(writes a snippet into your shell rc):

```bash
issue-flow --install-completion
```

Open a new shell afterwards. To print the script instead of writing it:

```bash
issue-flow --show-completion
```

This is Typer's built-in completer: command names and known options, not
dynamic values (issue numbers, workspace members). Subcommand `--help`
pages do not repeat these flags.

## When to use which

| Goal | Command |
| --- | --- |
| First-time setup, or add missing files only | `issue-flow init` |
| Pull newer templates after `uv tool upgrade issue-flow` (or similar) | `issue-flow update` |
| Parent folder of several git repos (first time) | `issue-flow workspace bootstrap --yes --default NAME` |
| Parent folder already has `issueflow-workspace.toml`; refresh members | `issue-flow workspace update` |
| Status / doctor / dirty-tree for every workspace member | `issue-flow workspace status` / `doctor` / `dirty` |
| Git status / fetch for every workspace member | `issue-flow workspace git status` / `fetch` |
| Which landed branches each workspace member could delete | `issue-flow workspace cleanup` (classify-only; agent path `/iflow-cleanup all`) |
| Write `issueflow-workspace.toml` only (members already scaffolded) | `issue-flow workspace init --default NAME` |
| Refresh every unlocked registered repo | `issue-flow update --all` |
| Add / remove a root in the user-global registry | `issue-flow register` / `unregister` |
| Replace generated scaffolds without upgrading logic | `issue-flow init --force` |
| Rebuild the graphify knowledge graph | `issue-flow graphify` |
| See where every issue stands (focus / parked / solved / GitHub) | `issue-flow status` |
| Audit or repair dirty `.issueflows/` folders | `issue-flow doctor` (or `/iflow-status doctor`) |
| Tab-complete subcommands in your shell | `issue-flow --install-completion` |
| Let an agent resolve lifecycle state / sweep / capture deterministically | `issue-flow agent ...` |
| Condense old solved issues into a dated summary (recoverable via git) | `/iflow-cleanup archive` (summary is agent-written; `issue-flow agent archive …` for the delete step) |

## `issue-flow init` { #issue-flow-init }

| Argument / Option  | Description |
| ------------------ | ----------- |
| `PROJECT_DIR`      | Project root directory. Defaults to `.` (current directory). |
| `--force`, `-f`    | Overwrite generated commands, rules, and workflow doc instead of skipping them. |
| `--skip-dep-check` | Skip the external-CLI dependency check (`git`, `gh`) and the confirmation prompt that follows if anything is missing. Useful in automation. |
| `--editor`, `-e`   | AI coding tool(s) to scaffold for: `cursor` (default), `claude`, `opencode`, `codex`, or `all`. Repeatable (`-e cursor -e claude`). See [Editor support](editors.md). |
| `--mode`, `-m`     | Scaffolding mode — which workflow surfaces to install: `standard` (default, full workflow), `novice` (guided setup + linear lifecycle, and seeds settings that stop at each step), or `simple` (markdown-only lifecycle). Persisted to `.issueflows/config.toml`; `update` honours it. See [Modes](configuration.md#modes). |
| `--skill-level`    | Skill level — controls quality-tooling recommendations: `basic` (minimal), `standard` (default), `advanced` (opinionated type checking / linting / pre-commit guidance). Persisted to `.issueflows/config.toml`; `update` honours it. See [Skill levels](configuration.md#skill-levels). |
| `--install-hooks`  | Also install the opt-in git `pre-commit` hook. See [`issue-flow hooks`](#issue-flow-hooks). |

Running `init` again without `--force` is safe: generated scaffold files that
already exist are skipped, and **issue markdown under `.issueflows/` is never
touched** by `init` or `update`. The project brief at
`.issueflows/04-designs-and-guides/this-project.md` is also user-owned: `init`
creates it only when missing, even with `--force`. When the CLI detects an
existing scaffold, it reminds you about `update` and `--force`.

If a dependency is missing, `issue-flow init` prints the installation hints
and asks whether to continue anyway. You can bypass the prompt in automation
with `issue-flow init --skip-dep-check` (the same flag is available on
`issue-flow update`), and the prompt is also auto-skipped when stdin is not
a TTY (e.g. CI pipelines).

## `issue-flow update` { #issue-flow-update }

| Argument / Option  | Description |
| ------------------ | ----------- |
| `PROJECT_DIR`      | Project root directory. Defaults to `.` (current directory). |
| `--skip-dep-check` | Skip the external-CLI dependency check (`git`, `gh`) and the confirmation prompt that follows if anything is missing. |
| `--editor`, `-e`   | AI coding tool(s) to refresh for: `cursor` (default), `claude`, `opencode`, `codex`, or `all`. Repeatable. See [Editor support](editors.md). |
| `--force`, `-f`    | Overwrite a packaged skill directory even when it looks foreign (symlink, extra files, or content hash ≠ last render stamp). |
| `--all`            | Walk the user-global `registry.toml` and run `update` on every unlocked root. Missing and locked roots are listed and skipped. No `issueflow-workspace.toml` required. Forwards `--editor`, `--skip-dep-check`, and `--force`. |
| `--workspace`      | With `--all` only: also union members of the nearest `issueflow-workspace.toml` (from `PROJECT_DIR`). Same absolute root in both sets is updated once. Without `--all` this flag errors. |
| `--json`           | With `--all`, emit ok / skip / fail counts and per-root results. |

`issue-flow init` and `issue-flow register` add the current root to
`$XDG_CONFIG_HOME/issue-flow/registry.toml` (or `%APPDATA%\issue-flow\`
on native Windows). `issue-flow register --discover [START]` walks START
(default `.`) for existing `.issueflows/` trees (depth-capped, no
symlink follow), lists them, and writes only after confirm (`--yes`
skips the prompt). It is never invoked from `update --all`, `init`, or
`workspace update`. `unregister` removes a root. Relative paths are rejected.
A single-repo `update` still runs on a locked root — lock is a bulk-update
skip only. See [Per-repo lock](configuration.md#per-repo-lock).

Use `update` after upgrading the **issue-flow** package to refresh the packaged
skills, command files where supported, rules file(s), and
`docs/issue-workflow.md` from the version you have installed. This
**overwrites** those generated files (unlike a plain second `init`) and prunes
retired generated command/skill files, but **skips** a packaged skill path that
is not ours (symlink, extra files, or stamp mismatch) unless `--force`. It still does not modify arbitrary files
under `.issueflows/` (for example your `issue*_original.md` /
`issue*_status.md` files), and it creates any **new** `.issueflows/`
subdirectories required by the current package. If
`.issueflows/04-designs-and-guides/this-project.md` is missing, `update`
recreates the starter brief; if it exists, user content is preserved. `update`
also respects the project's persisted [mode](configuration.md#modes): it
refreshes only that mode's surfaces (and prunes any that the mode excludes). To
change mode, re-run `issue-flow init --mode <id>`.

**Upgrading across the command merge (#406).** One `update` run brings a
project scaffolded with the older 30-command surface up to date. It removes
every retired skill folder and generated command file that issue-flow wrote
(per editor, in the canonical store, and stamped user-global copies), rewrites
retired stems in `config.toml` (`[modes.*]` lists and
`[issueflow.step_profiles]` keys, for example `iflow_yolo` → `iflow_run`),
refreshes the managed Linguist block, and forgets stale skill stamps. A retired
skill folder you edited is left in place and reported; `issue-flow doctor`
lists it as `retired_editor_skill`. In a mode's `remove` list, removing part
of a merged command (say `gh_ci`) no longer removes anything; removing all four
of `yolo` / `cycle` / `auto` / `drive` removes `iflow-run`.

## `issue-flow hooks` { #issue-flow-hooks }

An opt-in git `pre-commit` hook. On each commit it moves every `issue<N>_*`
group whose status file says `- [x] Done` from `01-current-issues/` to
`03-solved-issues/`, and stages exactly those paths, so the move lands in the
same commit. Unfinished groups stay where they are: a commit mid-work is
normal, and parking is `/iflow-pause`'s job.

```bash
issue-flow hooks install     # or: issue-flow init --install-hooks
issue-flow hooks status
issue-flow hooks uninstall
issue-flow hooks run pre-commit   # what the hook calls; safe to run by hand
```

- The script lives at `.issueflows/hooks/pre-commit` (commit it if your team
  wants it) and is symlinked into the directory `git rev-parse --git-path hooks`
  reports, so `core.hooksPath` (Husky) and linked worktrees work. Where
  symlinks are unavailable (Windows without developer mode) it is copied.
- An existing hook that is not issue-flow's is never replaced; `install`
  refuses and prints the line to add to it (`--force` replaces it).
- With the [pre-commit framework](https://pre-commit.com/), skip `install` and
  add a local hook instead:

  ```yaml
  - repo: local
    hooks:
      - id: issue-flow-route
        name: issue-flow route done issues
        entry: issue-flow hooks run pre-commit
        language: system
        pass_filenames: false
        always_run: true
  ```

- The hook never blocks a commit: if `issue-flow` is not on `PATH`, or the run
  fails, it prints one line and exits 0. Skip it once with
  `git commit --no-verify` or `ISSUEFLOW_SKIP_HOOKS=1`.
- `issue-flow update` re-renders an installed script; it never installs one.

## `issue-flow graphify` { #issue-flow-graphify }

Rebuilds the optional knowledge graph. See
[the graphify integration guide](graphify.md) for the full story (enabling,
API keys, subcommand pass-through).

## `issue-flow status` { #issue-flow-status }

A **read-only** overview of where every issue stands — the same picture the
`/iflow-status` skill produces, but computed deterministically in Python. It
reports the focus issue and its lifecycle stage, parked work, the solved-issue
count, and (unless `--local`) open GitHub issues cross-referenced against your
local `.issueflows/` folders.

| Argument / Option | Description |
| ----------------- | ----------- |
| `PROJECT_DIR`     | Project root directory. Defaults to `.` (current directory). |
| `--local`         | Skip the GitHub query; report only the local `.issueflows/` state. |
| `--json`          | Emit a machine-readable JSON object instead of the human-readable text report. |

A missing or unauthenticated `gh` never fails the command — the GitHub section
is simply skipped and noted.

## `issue-flow doctor` { #issue-flow-doctor }

Audit the local `.issueflows/` tree for **dirty** conditions (multiple focus
groups, leftovers in `01-current-issues/`, duplicates across folders, and
similar) and **report-only** extras such as un-scaffolded editor dirs or
unmanaged skill folders under an in-use `<agent_dir>/skills/`. Optionally apply
**safe repairs** on confirmation — creating missing tree folders and sweeping
non-focus groups using the same rules as `issue-flow agent sweep`. Unmanaged
skill dirs are never deleted or imported.

Doctor also lints every skill folder under each editor's `<agent_dir>/skills/`
against the [Agent Skills spec](https://agentskills.io/specification)
(`skill_spec_*` codes): `name` is lowercase-hyphenated and matches its folder,
`description` is present, at most 1024 characters, with no XML-style tags such
as `<N>`. A broken packaged skill is an **error**; the same problem in your own
skill is a **warning**. Unknown frontmatter keys warn (issue-flow's own
`disable-model-invocation` and `issue-flow-version` are known). Two authoring
hints are **info**: a `SKILL.md` body over 500 lines, and a side file over 100
lines without a `Contents` list.

| Argument / Option | Description |
| ----------------- | ----------- |
| `PROJECT_DIR`     | Project root directory. Defaults to `.` (current directory). |
| `--fix`           | Apply safe repairs (`mkdir` + sweep). Without this flag, audit only. |
| `--except`, `-x`  | With `--fix`, issue number to keep in `01-current-issues/`. |
| `--dry-run`       | With `--fix`, preview repairs without touching files. |
| `--json`          | Emit a machine-readable JSON object. |

Exit code is `1` when the audit finds any **error**-severity finding (for
example ambiguous multi-focus or duplicate groups across folders).

## `issue-flow agent ...` { #issue-flow-agent }

!!! note "Mostly for skills, not humans"

    The scaffolded skills call these helpers for you. You rarely need to
    run them by hand, except `agent setup-status` and `agent pr-ready`.

The `agent` sub-app exposes the deterministic, mechanical building blocks the
scaffolded skills repeat over and over, so an AI agent can ask the tool for an
answer (ideally with `--json`) instead of re-deriving lifecycle state by hand.
The scaffolded skills/commands use these as an **optional fast path** and fall
back to their manual steps when the CLI is not installed, so nothing breaks if a
project never installs `issue-flow`.

| Command | What it does |
| --- | --- |
| `agent setup-status` | **Read-only** readiness report behind [`/iflow-setup`](issue-workflow.md): which of `uv` / `git` / `gh` are on `PATH`; whether this directory is a git repository *of its own* (a folder merely sitting inside another checkout is reported with its `enclosing_repo`, not mistaken for a repo), has commits and an `origin` remote; whether `gh` is signed in; whether a `pyproject.toml` and an issue-flow scaffold exist. Adds `project_kind` (`new` / `existing`) and an ordered `blockers` list where each entry carries a `fix` command and `agent_may_run` — `false` for the steps a human must do (installing `uv`/`gh`, `gh auth login`, nesting a repo). Never prompts, never mutates, always exits 0. |
| `agent brief [N]` | Start of every lifecycle step: repository, issue, branch state, test command, test evidence, plan excerpt, files, and next command in one read-only call. Exit 1 lists `blockers` a person must settle (which repository, which issue). |
| `agent state` | Resolve the focus issue (branch-derived number wins, else the single current group), its lifecycle stage (`init`/`plan`/`start`/`close`), and the suggested next command. Also reports `cli_version`, `skills_version` (the `issue-flow-version` stamp on the rendered `iflow` skill) and `version_drift` — true when the two differ, meaning the skills were rendered by an older/newer CLI and `issue-flow update` is due. |
| `agent preflight` | Branch hygiene report: default branch, clean/dirty working tree, `dirty_paths` + `issueflows_only` (JSON), ahead/behind vs `origin/<default>`, a stale-branch flag when the issue is already archived, and the same `cli_version` / `skills_version` / `version_drift` fields (drift adds a `notes` entry). Runs `git fetch --prune` first. |
| `agent switchback` | The mechanical "switch back when safe" half of `/iflow-close`: refuses (exit 1) while the working tree is dirty — listing the paths — else runs `git switch <default>` and `git pull --ff-only`. A refused fast-forward is reported, never forced. Never deletes branches (that stays in `/iflow-cleanup`). |
| `agent sync-branch` | Bring the current issue branch up to date with `origin/<default>` before merging, so commits that landed during the issue are included instead of surfacing as a `CONFLICTING` PR at merge time. Refuses (exit 1) on a dirty tree or the default branch; otherwise fetches and rebases (`--strategy merge` merges instead). Conflicts confined to **bookkeeping files** are resolved keep-both and reported per path in `resolvers`: the changelog where both sides only add `## [Unreleased]` bullets (in-flight bullet **last**), and additive bullets / table rows in `<issueflows>/04-designs-and-guides/*.md` or any `issue<N>_status.md`. Every other conflict (product code, headings, prose, edited lines) aborts the operation, leaves the branch untouched, and exits 1. A branch **stacked on a squash-landed parent** is detected automatically (`base_detected`, `base`, `dropped_commits`; the parent must be provably landed — merged PR, zero `git cherry` unique commits, or its touched files byte-identical on `origin/<default>`) and replayed with `git rebase --onto` so only the child's own commits move; `--base REF` sets the parent explicitly (must be an ancestor of `HEAD`; rebase strategy only). Never pushes — the `--force-with-lease` push stays in `/iflow-close`. |
| `agent apply-changelog` | Apply a deferred changelog bullet on the **default** branch (`--issue N`). Reads `### Deferred changelog` from `issue<N>_status.md` (current, then solved) and writes `HISTORY.md` / the configured changelog. Refuses (exit 1) on an issue branch. No-op when the file is missing, the close step chose `nohistory`, or the bullet is already present. Kept for a status file that already has that block. Close and cleanup no longer call it. |
| `agent self-update` | Upgrade the `uv tool` install (`uv tool install issue-flow@latest`) then run `issue-flow update` on the project. Skips (exit 0) when the install is editable or a local path. Hard-fails when `uv` is missing or either step fails. Used by `/iflow-cleanup` when `on_bleeding_edge` is on. |
| `agent verify` | Run the project's tests as the local gate for close and merge. With `essential_tests` on: the essential suite plus every test file the branch changed; otherwise (or with `--full`) the full suite. The command comes from `test_command` in `config.toml`, else is detected (uv, or poetry). Exit 0 only when tests ran and passed; a run that collects no tests (pytest exit code 5) is a failure. Each run records evidence in the worktree's git folder (`git rev-parse --git-path issue-flow/evidence.json`): commit, hash of the code, commands, exit codes, test counts and time. `--check` runs nothing and exits 0 only when that evidence passed on exactly the current code. Committing or moving `.issueflows/` files keeps it fresh; any other edit makes it stale. After two failed runs of the same step on changed code it writes `issue<N>_handoff.md` (field `handoff`) with the evidence, so that a new session can continue from the file; a later pass marks it resolved. |
| `agent pr-ready` | **Read-only** merge-ready classifier for an open PR (`[N]`, or the current-branch PR). Reports `ready` / `pending` / `blocked` / `unknown` from draft, review, mergeability, and **required** checks (optional noise such as Cursor Approval does not block `UNSTABLE` + `MERGEABLE`). Exit 0 only when `ready`. `--watch` polls until ready, blocked, or `checks_watch_minutes` elapses. Never merges. `--hands-off` is the gate for a merge without a person: it also requires fresh `agent verify` evidence for the PR head, waits for CI that has not reported yet, reports `ci: none` when the repository has no CI, and exits 0 for an already `merged` PR. `--yolo` adds the `yolo_max_files` / `yolo_max_lines` limits and lists files the plan does not mention. |
| `agent branches` | **Read-only** remote audit for `/iflow-cleanup include GitHub`: classifies `origin/*` into `deletable` (tip fully in the default branch, no open PR), `unique_work` (unique commits and/or an open PR, with commit onelines + shortstat), and `skipped` (default, protected, uncomparable). Never deletes a remote — that stays in the skill's Phase B confirm. |
| `agent local-branches` | **Read-only** local audit for `/iflow-cleanup` Phase A. `git branch -d` applies a *reachability* test, so in a squash-merging repo it refuses every landed branch; this reports what is actually safe to remove: `reachable` (plain `-d` works), `squash_landed` (unreachable but every commit patch-equivalent to the default), `merged_pr_divergent` (merged PR, tip still differs, and **no** unique commit newer than the merge — a squash rewrite rather than new work), `unique_work` (never delete), and `skipped` (current, default, protected, uncomparable). Every entry carries a `tip` short SHA so a delete is recoverable with `git branch <name> <tip>`. One batched `gh pr list` supplies the PR evidence. Never deletes a branch. |
| `agent version-plan` | **Read-only** next-version planning for the version step of `/iflow-close`: detects the release strategy from `pyproject.toml` (static `[project] version` → uv; `dynamic = ["version"]` + setuptools-scm/hatch-vcs/versioningit → git tag), reads the current version (static field or latest tag), applies the PEP 440 bump arithmetic (`--bump` repeatable; omitted → the pre-release-aware default), and prints the exact commands. Never edits files or creates tags; a filled `this-project.md` release section is flagged (`brief_release_section`) and wins over detection. |
| `agent epic-status` | **Read-only** progress for a staged epic: parses `.issueflows/05-epics/epic<N>_plan.md` (the structure `/iflow-issue epic` writes) and cross-references published issue states via `gh` — stages with per-issue state and blockers, the current stage, and the next open, unblocked candidates. `--local` skips the GitHub lookups. Exit 1 when no plan file exists. |
| `agent queue` | **Read-only** execution-queue planner for the cycling workflow. Exactly one source — explicit issue numbers, `--label L`, or `--epic N` (the epic's current stage). Parses `Depends on #N` / `Blocked by #N` lines, topologically orders the queue, and reports `blocked` (open deps outside the queue), `skipped_closed`, and `independent` (no dependency relation to any other member — parallel-safe). A dependency cycle aborts with exit 1, naming the members; the explicit-numbers source refuses a partial fetch so a typo never shrinks the queue silently. |
| `agent resolve` | Resolve project root, owner/repo, branch, and sibling scaffolds — for [multi-root workspaces](editors.md#multi-root-workspaces). When no scaffold is found walking up, falls back to the **default member** from a workspace-root `issueflow-workspace.toml` (reported as `resolved_via_workspace_default: true`); explicit hints and the nearest scaffold always win. |
| `agent sweep` | Archive `issue<N>_*` groups out of `01-current-issues/` to `03-solved-issues/` (Done) or `02-partly-solved-issues/` (not Done). Use `--except N` to keep the focus issue and `--dry-run` to preview. |
| `agent audit` | Audit `.issueflows/` for dirty conditions (alias for `issue-flow doctor`). Exit `1` on error-level findings. |
| `agent repair` | Apply safe repairs (alias for `issue-flow doctor --fix`). Use `--except N` and `--dry-run` like `agent sweep`. |
| `agent archive` | Mechanical deletion half of `/iflow-cleanup archive`: remove the chosen groups' files from `03-solved-issues/` and report the pre-archive HEAD sha (for the recovery ref in the summary file). Summarising into `YYYY-MM-DD_archived_issues.md` stays agent-side. Refuses when a requested issue has no solved group. `--dry-run` to preview. |
| `agent capture N` | Fetch GitHub issue `N` with `gh` and write `issue<N>_original.md` (the `## Original issue text` body). Prints the comments payload so the agent can triage them; comment triage stays agent-side. Use `--repo`, `--force`, `-C`. |

All `agent` commands accept `--json` and degrade gracefully: read-only commands
never hard-fail when `git`/`gh` is missing (they return partial data with a
note), while `agent capture` needs `gh` and exits non-zero with a hint when it
is unavailable or the fetch fails. `agent archive` needs a clean working tree
and refuses when any requested issue has no files under `03-solved-issues/`.
`agent switchback` likewise refuses on a dirty tree and exits non-zero when any
git step fails, so an agent can safely treat exit 0 as "on an up-to-date
default branch". `agent sync-branch` is the one command that rewrites history
(a rebase), and only ever on the issue branch: it refuses on a dirty tree,
aborts the rebase on any conflict it is not allowed to resolve, and never
pushes — so exit 0 means "the branch now contains the default branch" and
exit 1 means "nothing changed, a human decides".

## `issue-flow guidance` { #issue-flow-guidance }

Choose how much the skills spell out, and re-render them.

```bash
issue-flow guidance            # print the level
issue-flow guidance lean       # frontier models: goals, limits, evidence
issue-flow guidance guided     # smaller models: numbered steps (default)
```

It writes `[issueflow].guidance` and runs the same render as `issue-flow update`.
Commands, checks, and merge rules are the same in both levels. Step by step:
[Choose a guidance level](how-to/guidance-level.md).

## `issue-flow prep` { #issue-flow-prep }

Older name for the same setting. `issue-flow prep fable` is `guidance lean` plus
`caveman_default = false`, and asks once unless `--yes`. `issue-flow prep off` is
`guidance guided` and leaves `caveman_default` as it is.

## `issue-flow config add` { #issue-flow-config-add }

Creates `.issueflows/config.toml`, seeded from `.env` (or issue-flow defaults).
See [Creating config.toml](configuration.md#creating-configtoml).

## `issue-flow workspace init` { #issue-flow-workspace-init }

Creates `issueflow-workspace.toml` at the **workspace root** — the folder that
contains several scaffolded member repos — so lifecycle commands invoked from
outside any single repo (typically the workspace root) can fall back to a
declared **default ("parent") member** instead of stopping to ask.

| Argument / Option | Description |
| ----------------- | ----------- |
| `WORKSPACE_DIR`   | Workspace root directory. Defaults to `.` (current directory). |
| `--default`       | Member folder name lifecycle commands default to. Must be a scaffolded member; with exactly one member it is chosen automatically. |
| `--force`, `-f`   | Overwrite an existing registry file. With `--code-workspace`, also drop extra relative folders that are not members. |
| `--code-workspace` | Opt-in: add toml members as `folders[].path` in a VS Code/Cursor `*.code-workspace` file. Off by default. |
| `--code-workspace-path` | Explicit multi-root file (required when more than one `*.code-workspace` exists). Implies `--code-workspace`. |
| `--json`          | Emit a machine-readable JSON object. |

Members are auto-discovered (immediate child directories carrying an
`.issueflows/` tree); the command refuses when there are none, and when
`--default` names something that is not a scaffolded member — a typo must
never redirect git operations. The registry only ever fills the bottom of the
resolution order: explicit `root:`/`repo:` hints, the nearest scaffold, and
the issue-branch heuristic all still win. Step-by-step:
[Use issue-flow in a folder of repos](how-to/workspaces.md). See also
[multi-root workspaces](editors.md#multi-root-workspaces).

## `issue-flow workspace bootstrap` { #issue-flow-workspace-bootstrap }

First-time path for a **parent folder of git sibling repos**. Classifies
immediate child directories that are their own git top-level (skips non-git
folders and nested work trees). Without `--yes` this is classify-only.
With `--yes` it runs `issue-flow init` on unscaffolded members, then
`workspace init`. Does not write `.issueflows/` on the parent and does not
`git init` children.

| Argument / Option | Description |
| ----------------- | ----------- |
| `WORKSPACE_DIR`   | Workspace root directory. Defaults to `.`. |
| `--default`       | Required with `--yes` when more than one git member is present. |
| `--yes`           | Init unscaffolded members and write `issueflow-workspace.toml`. |
| `--force`, `-f`   | With `--code-workspace`, drop extra relative folders that are not members. Toml members are always refreshed on `--yes`. |
| `--code-workspace` | With `--yes`, also sync a VS Code/Cursor `*.code-workspace` folder list. Off by default; `--yes` is not implied. |
| `--code-workspace-path` | Explicit multi-root file (required when more than one exists). Implies `--code-workspace`. |
| `--skip-dep-check`| Skip the git/gh dependency prompt. |
| `--editor`, `-e`  | Forwarded to each member `init`. |
| `--json`          | Emit a machine-readable JSON object. |

`/iflow-setup` (also installed user-global) is the agent-facing counterpart:
classify, confirm, then `workspace bootstrap --yes`. Step-by-step:
[Use issue-flow in a folder of repos](how-to/workspaces.md).

## `issue-flow workspace update` { #issue-flow-workspace-update }

Refresh packaged scaffolds in every scaffolded member of an
`issueflow-workspace.toml`. Walks **up** from `WORKSPACE_DIR` to find the
toml, so you can run this from a member repo. Then runs `issue-flow update`
in each member that has a `.issueflows/` tree. Each repo keeps its own
`mode` and `skill_level` from its `config.toml`.

| Argument / Option  | Description |
| ------------------ | ----------- |
| `WORKSPACE_DIR`    | Start directory. Defaults to `.`. Walks up for `issueflow-workspace.toml`. |
| `--skip-dep-check` | Skip the git/gh dependency prompt (forwarded to each member `update`). |
| `--editor`, `-e`   | Forwarded to each member `update`. |
| `--json`           | Emit a machine-readable JSON object. |

Does not discover or register roots (`register --discover` is a different
command). After `uv tool upgrade issue-flow`, this is the usual refresh
for a parent folder of repos. Then `workspace dirty` shows which members
have uncommitted scaffold changes. Recipe:
[Use issue-flow in a folder of repos](how-to/workspaces.md).

## `issue-flow workspace status` { #issue-flow-workspace-status }

Read-only status overview for every scaffolded workspace member (same
payload as `issue-flow status`, nested per member). Locked members are
listed and skipped. One member failure does not abort the rest.

| Argument / Option | Description |
| ----------------- | ----------- |
| `WORKSPACE_DIR`   | Start directory. Defaults to `.`. Walks up for `issueflow-workspace.toml`. |
| `--local`         | Skip the GitHub query in each member. |
| `--json`          | Emit `{workspace_root, members:[{name,path,status}]}`. |

`/iflow-status workspace` (or cwd = workspace root) is the agent path.

## `issue-flow workspace doctor` { #issue-flow-workspace-doctor }

Audit `.issueflows/` in every scaffolded member. **No `--fix`.** Repair
one repo at a time with `issue-flow doctor --fix -C <member>`.

| Argument / Option | Description |
| ----------------- | ----------- |
| `WORKSPACE_DIR`   | Start directory. Defaults to `.`. Walks up for `issueflow-workspace.toml`. |
| `--json`          | Emit `{workspace_root, members:[{name,path,audit}]}`. |

`/iflow-status doctor workspace` is the agent path.

## `issue-flow workspace dirty` { #issue-flow-workspace-dirty }

Classify each member's working tree: `clean`, `issueflows_only`, `mixed`,
or `unknown`. Does not commit or push. Use after `workspace update` so
agents can land scaffold dirt per repo (chore branch if on default).

| Argument / Option | Description |
| ----------------- | ----------- |
| `WORKSPACE_DIR`   | Start directory. Defaults to `.`. Walks up for `issueflow-workspace.toml`. |
| `--json`          | Emit `{workspace_root, members:[{name,path,class,dirty_paths}]}`. |

## `issue-flow workspace git` { #issue-flow-workspace-git }

Read-only **git** snapshot for every scaffolded member (`status`, the
default verb): branch, dirty paths, ahead/behind vs `origin/<default>`.
Does not fetch. `fetch` runs `git fetch --prune` only (continue-on-fail).
No pull, rebase, merge, or push.

Distinct from `workspace status` (issue-flow lifecycle) and
`workspace dirty` (post-update dirt class).

| Argument / Option | Description |
| ----------------- | ----------- |
| `WORKSPACE_DIR`   | Start directory. Defaults to `.`. Walks up for `issueflow-workspace.toml`. |
| `--json`          | Emit `{workspace_root, members:[…]}`. |

`/iflow-status git` (chat: `iflow status git`) is the agent path.

## `issue-flow workspace cleanup` { #issue-flow-workspace-cleanup }

Post-merge branch cleanup across every scaffolded member — the workspace
loop behind `/iflow-cleanup all`. **Classify-only by default.** For each
member it runs `git fetch --prune`, classifies the default branch
(`default-sync`), buckets local branches exactly like
[`agent local-branches`](#issue-flow-agent) (`reachable` /
`squash_landed` / `merged_pr_divergent` / `unique_work` / `skipped`, tip
SHA on every entry), lists linked worktrees, and computes a Phase A1 /
A2 plan. Output is one table grouped by member.

Members are **refused and skipped** (reported, loop continues) when the
tree has product-code changes, HEAD is detached, there is no `origin`
remote, or the member is locked. `.issueflows/`-only dirt only blocks the
`switch` / `pull` step for that member. A member whose default cannot
fast-forward is listed with its `default-sync` action and is never
pulled, rebased, or pushed.

| Argument / Option | Description |
| ----------------- | ----------- |
| `WORKSPACE_DIR`   | Start directory. Defaults to `.`. Walks up for `issueflow-workspace.toml`. |
| `--json`          | Emit `{workspace_root, apply, members:[{name, path, skipped, reason, default_sync, buckets, worktrees, plan:{a1,a2}, applied}], totals}`. |
| `--dry-run`       | Classify only, even when `--apply` is given. |
| `--no-fetch`      | Skip `git fetch --prune` in each member. |
| `--apply`         | Run Phase A1 per member: `switch <default>`, `pull --ff-only` (only when `default-sync` says `even` / `ff_only`), remove reachable worktrees, `git branch -d` on `reachable`. For non-interactive callers; the skill asks first. |
| `--yes-delete-squash-landed` | With `--apply`: also Phase A2 — `git branch -d`, then `-D` on refusal, for `squash_landed` / `merged_pr_divergent`. Every deletion is reported as `<name> <tip> <flag>`; recover with `git branch <name> <tip>`. Never touches `unique_work`. |
| `--extra-root PATH` | Include a scaffolded repo outside the registry (repeatable). |

Exit `0` when no member failed (refused members are not failures), `1`
otherwise. `/iflow-cleanup all` is the agent path: one A1 confirm, one A2
confirm, and an optional Phase B confirm for the whole workspace.
