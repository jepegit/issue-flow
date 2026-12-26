# History

This file tracks notable changes to **issue-flow** per release.

Format is loosely based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Release tags live on GitHub: <https://github.com/jepegit/issue-flow/releases>.
Pre-0.2.2 entries are reconstructed from git history and PR titles and may be less precise
than the GitHub release notes they link to.

## [0.9.0] - 2026-12-26

<!-- changelog-ids: 6334eae0809d b4f4b1347b5e 3c23721b1682 a13802901a10 460e72b6474b d10e810a3f9c 54543a25d838 -->

- Add `issue-flow agent verify`, a local test gate that runs the essential suite plus every test file the branch changed, and fails when no tests ran.
- `issue-flow agent verify` records evidence of what was tested; `--check` rejects it after any later code edit, and close ticks Done only when it is fresh.
- Hands-off merges need tests that passed on exactly the PR's code and no failing or pending check; `yolo` also has a size limit (`yolo_max_files`, `yolo_max_lines`), and the `--auto` fallback is gone.
- New `issue-flow agent brief` gives an agent everything it needs to start a step in one call.
- New `issue-flow guidance lean|guided` matches the skills to frontier or smaller models with the same checks; it replaces `capable_model` and `step_directives`, and `issue-flow update` migrates both.
- After two failed test runs of one step, `issue-flow agent verify` writes a handoff file that a new session can continue from.
- Direct mode captures the issue in the new worktree and no longer stops on unrelated uncommitted files.

### Upgrading from 0.8.0

Run `uv tool upgrade issue-flow`, then `issue-flow update` in each project (or `issue-flow workspace update` for a folder of repos). Then check these points:

- **Projects without a `pyproject.toml` or `poetry.lock`:** set the test command, for example `issue-flow config set test_command 'npm test'`. Close now needs a test run recorded by `issue-flow agent verify`, which cannot detect the command there.
- **Hands-off merges stop more often.** A PR stays open when its tests are not fresh, a check fails, or a check is still pending after `checks_watch_minutes`. `yolo` also leaves a PR open above 10 changed files or 400 changed lines. Raise the limits with `yolo_max_files` and `yolo_max_lines` (`0` = no limit).
- **If you used `issue-flow prep fable`:** `update` changes `capable_model = true` to `guidance = "lean"`. In `lean`, `/iflow-plan` stops for your approval only when the plan has an open question or a risky change. Run `issue-flow guidance guided` to always be asked.
- **Everyone else** gets `guidance = "guided"`, which always asks unless you confirmed a hands-off run. `step_directives` and the `economy` / `reasoning` step profiles are removed from your config, and `ISSUEFLOW_STEP_DIRECTIVES` has no effect.

## [0.8.0] - 2026-11-15

<!-- changelog-ids: 7b8cd812ee43 0dfd670b9a63 c4ad52bc1ecf 5116c3c08a00 6746ff786c52 e33fba2b51f3 -->

- Lint every editor skill folder against the Agent Skills spec in `issue-flow doctor`, refresh the vendored skill-writing reference to writing-for-agents, and rewrite the lifecycle skills with third-person descriptions, positive phrasing, and one-hop references. (#268)
- Refresh verify_scaffold.py so it checks the eleven-command surface again. (#409)
- Positive-phrasing pass over the lifecycle mode files (follow-up to #268). (#410)
- Opt-in git pre-commit hook that moves done issue groups to solved-issues on commit. (#101)
- Add `/iflow-run direct` for capable models. (#415)
- Add `issue-flow prep fable`, which re-renders skills for Claude Fable 5.2 and similar models.

## [0.7.0] - 2026-10-24

<!-- changelog-ids: 69b526926973 -->

- Merge the 30 lifecycle commands into 11 commands with modes, shrink the always-on rule to about 680 words, and make `issue-flow update` migrate older scaffolds in one run. (#406)

## [0.6.0] - 2026-10-05

- Iterative fixes: docs-flow-diagram. (#397)
- Graphify totally gitignored. (#400)
- Create a mode that drives hands off. (#402)

## [0.5.17] - 2026-09-26

- Workspace-wide cleanup: `issue-flow workspace cleanup` classifies every member's local branches with the same code as `agent local-branches` (read-only by default; `--apply` runs Phase A1, `--apply --yes-delete-squash-landed` adds the `-D` phase with tip SHAs), skipping members with a dirty product-code tree, detached HEAD, or no `origin`, and never pulling a member whose default cannot fast-forward. `/iflow-cleanup all` consumes it with one A1 confirm and one A2 confirm for the whole workspace instead of one pair per repo. (#392)
- Epic #269 is complete: user-global config, per-repo lock, the project registry, and `update --all` shipped in stages #281–#298. (#269)
- Skills that create multi-line GitHub text now say to use `--body-file` or `git commit -F`. Bash `<<'EOF'` heredocs fail in Windows PowerShell. (#380)
- The 2026-09-12 remote-branch audit's three stale remotes were deleted after review: `140-agent-queue-cli`, `cursor/163-github-branches-e2ca`, and `cursor/gha-sync-issueflows-08d1`. Their work had already landed. (#267)

## [0.5.15] - 2026-09-26

- A `publish` label (`publish_label`, default `publish`; payloads `publish:<level>` or `publish:<version>`) bumps the version at close (default patch) and creates a GitHub release after merge. An illogical explicit version stops and asks. (#308)
- Opt-in knobs `cleanup_yes_a1` and `cleanup_yes_a2` skip the `/iflow-cleanup` Phase A confirms (A2 prints a warning on `issue-flow update`; tokens `ask a1` / `ask a2` force the prompt). `auto_cleanup` watches until the PR is merged, then runs cleanup, and does not merge. All three default off. (#388)

## [0.5.14] - 2026-09-26

- `on_bleeding_edge` lets `/iflow-cleanup` upgrade the installed CLI (`uv tool install issue-flow@latest`) and refresh the scaffold via `issue-flow agent self-update`. (#382)
- Drive / auto / cycle carry through under the overnight confirm: `yolo: no` issues run on a non-yolo lane (`cycle_nonyolo` = `merge` | `pr-only` | `stop`, token `nonyolo:<policy>`), `agent sync-branch` keeps both sides of additive design-guide / status-file conflicts and skips a squash-landed stacked parent (`--base`, auto-detected), "already merged" counts as success, drive cleanup may `-D` squash-landed branches, `agent state` / `preflight` report CLI-vs-skills `version_drift`, and `issue_flow.__version__` now comes from package metadata (the hard-coded `0.4.2a4` stamped every rendered skill stale). (#386)

## [0.5.13] - 2026-09-25

- Git processing all repos in workspace. (#381)

## [0.5.12] - 2026-09-25

- Option for not stopping in a cycle: `[issueflow].cycle_onfail` (`stop`|`skip`, default `stop`) sets the `/iflow-cycle` failure policy; per-run `onfail:` tokens still override. (#248)

## [0.5.11] - 2026-09-24

- Docs links now include `/en/latest/`, so they no longer return 404 on Read the Docs. This covers scaffolded templates, `llms.txt` and the README. (#342)
- Docs no longer link to design notes outside the published site. The Getting started page now lists prerequisites, and the CLI reference says the `agent` helpers are mostly for skills. (#343)
- CI now builds the docs site and fails on broken internal links (lychee). External links are reported but never block a PR. Run it locally with `scripts/check_doc_links.sh`. (#344)
- Fixed dead external links: the graphify site (`graphify.net`, mangled to `iflow-graphify.net` in scaffolded rules and skills), graphify's license, the lychee install guide and PEP 440. (#353)
- The docs site navigation is now grouped into tabs (Getting started, How-to guides, Reference, For agents, Project), and the How-to index is grouped by situation. (#346)
- New Concepts page in the docs: the issue lifecycle, the `.issueflows/` folder, on-path vs off-path commands, where the agent stops to ask, and a glossary. (#347)
- The docs home page is now a short pitch, the quick start, and three entry points (new users, specific tasks, AI agents). Home, Getting started and README now share one quick start. (#348)
- `issue-flow agent queue` no longer treats closed issues outside the queue (such as an earlier epic stage) as open blockers, and an issue that depends on a blocked issue is now blocked too, instead of being queued ahead of it. (#364)
- The scaffolded `docs/issue-workflow.md` is now an editor-neutral **command reference**: one table of every command, with its on/off path and the modes that install it, grouped by purpose, and the same When / Arguments / What it does / What it asks you / Result / Related layout for each command. `/iflow-pr-sync` and `/iflow-doctor` now have their own sections. Run `issue-flow update` to refresh it in your projects. (#358)
- The configuration docs now start with the common changes, and have one table of every `config.toml` setting with its type, default and effect. A test keeps that table in sync with the code. How settings are resolved (precedence, user-global config, environment-only variables) moved to the end. (#359)
- New Troubleshooting page in the docs covering common first-hour problems: `gh` not signed in, `issue-flow` not on PATH, commands missing from the editor, stale skills after an upgrade, squash-merged branches, several issues marked current, a refused pull, conflicting PRs, and WSL/Windows config paths. (#360)
- The docs now have Mermaid diagrams: the issue lifecycle, what `iflow` runs next, how issue files move between folders (on Concepts), and the epic flow. They render in both light and dark mode. (#361)
- New how-to guides: run a fix session, write a good issue, split a big issue, do ops work without a PR, and drive an epic hands-off. The command reference links to them. (#362)
- You can now choose where issue worktrees go. Set `worktrees_dir` (for example `issue-flow config set --global worktrees_dir ~/worktrees`) to keep them in one common folder. Repos inside a workspace folder keep their worktrees next to them unless `worktrees_in_workspace = false`. A missing folder falls back to the old location with a note, and `issue-flow agent worktree-add` reports which rule applied. (#328)
- New docs page, "A sample session": one real issue (#328) from `iflow pick` to `iflow cleanup`, showing what the agent printed and every place it stopped to ask. It is linked from Getting started. (#363)

## [0.5.10] - 2026-09-23

- Workspace-wide status, doctor, and dirty commands; opt-in `/iflow-cleanup workspace`. (#318)
- No iflow init in agents. (#339)

## [0.5.9] - 2026-09-23

- Noob Recommended should follow epic session, not raw `next_command`. (#337)

## [0.5.8] - 2026-09-23

- Tighten pr-ready when required flags are omitted; CI on 3.12–3.14. (#321)
- Workspace bootstrap: print the exact next command when --default is required. (#322)
- Workspace bootstrap --yes refreshes members in an existing toml. (#323)
- Opt-in: sync *.code-workspace folders with workspace members. (#324)
- Noob mode. (#307)
- Add a config knob to default to inplace (no sibling worktree). (#329)
- /iflow-epic start: one-and-ask session so /iflow can continue an epic without typing pick. (#333)

## [0.5.7] - 2026-09-20

- Help agents watch until a PR is merge-ready. (#317)

## [0.5.6.post2] - 2026-09-20

- Iterative fixes: agent-facing help. (#315)

## [0.5.6.post1] - 2026-09-20

- Iterative fixes: workspace docs. (#313)

## [0.5.6] - 2026-09-20

- Need a global iflow initialisation command. (#310)

## [0.5.5] - 2026-09-19

- `/iflow-drive <N>` compose-only path: draft epic, publish all stages, `/iflow-auto` each epoch, final review, local `-d` cleanup, then `/iflow-status`. (#306)

## [0.5.4] - 2026-09-19

- Default-branch diverge: ff-only fails after unpushed home commits + a squash merge. (#303)

## [0.5.3] - 2026-09-18

- Tests for native Windows `%APPDATA%` user-global paths; WSL still ignores the Windows home. (#298)
- Opt-in `register --discover` walks a start dir for `.issueflows/` trees (confirm before write). (#297)
- `update --all --workspace` unions registry roots with the nearest workspace members (one update per resolved path). (#296)
- Materialize `both` stems (`caveman`, `grill-me`, `gh-ci`) into per-editor user-global skill dirs on `init` / `update`. (#293)
- Confirm opencode's user-global skill path (`~/.config/opencode/skills/`). (#292)
- Registry of issue-flowed projects + `update --all`. (#287)
- Per-repo lock flag (`[issueflow] locked`, `ISSUEFLOW_LOCKED` process override). (#286)
- User-global config file + resolve precedence. (#285)
- Skill split — which packaged stems are global vs project-local. (#282)
- Design doc — user-global config, lock, registry, update-all. (#281)
- Prevent HISTORY conflicts: defer_changelog (write on default after merge). (#288)

## [0.4.20] - 2026-09-17

- **Doctor reports unmanaged editor skills (#277).** `issue-flow doctor` / `agent audit` list skill directories under in-use editor trees whose names are not packaged `SKILL_DIRS` outputs. Report-only INFO findings; `--fix` does not delete them.
- Learn from skillbook. (#275)
- **Update skips foreign packaged skill dirs (#276).** `issue-flow update` warns and skips a packaged skill path that is a symlink, has extra files, or drifted from the last-write stamp. `--force` overwrites.

## [0.4.18] - 2026-09-16

- **Epic/auto docs: stage publish, revise, and auto examples (#271).** Expand `docs/how-to/epics.md` and `auto-mode.md`, and mirror the same guidance in `docs/issue-workflow.md` §§ `/iflow-epic` and `/iflow-auto`.

- **How-to nav as section index (#265).** Use bare `how-to/index.md` as the Zensical section index so guides render as proper subchapters (drop labeled Overview row).

- **Task-oriented How-to guides on the docs site (#262).** New `docs/how-to/` section (nav + ≥8 short procedural pages including epics and auto), linked from Getting started and Home.
- **Worktree tweak (#273).** Drop the open-window option from start skills; after `/iflow-close` opens or merges a PR, remove the sibling worktree (`auto_remove_worktree`, default true).

## [0.4.15] - 2026-09-12

- **Opt-in vendored pstack skills (#249).** Config `pstack_skills` (or `ISSUEFLOW_PSTACK_SKILLS`) scaffolds a curated subset of Lauren Tan's pstack library next to the iflow skills; off by default. Shipped in #250; this close adds the missed changelog line and archives tracking.
- **Multi-PR HISTORY refresh via `/iflow-pr-sync` (#260).** New `issue-flow agent pr-sync` loops open DIRTY/behind PR heads through worktrees, reuses keep-both `[Unreleased]` resolution from `sync-branch`, and force-with-leases; skill + cleanup offer; design doc `pr-queue-sync.md`. Part B `defer_changelog` deferred.

## [0.4.14] - 2026-09-12

- Iterative fixes: agent-name-issue-no-confirm. (#258)
  - `[issueflow].fix_auto_name` — agent invents `/iflow-fix` session title/slug without a separate naming confirm (create issue+branch still confirms).
  - `issue-flow config show|set|edit` — view effective/persisted knobs, set one key, or open `config.toml` in `$VISUAL`/`$EDITOR`.

## [0.4.13] - 2026-09-11

- Worktree + separate window on pick/issue start (keep home on default). (#255)

## [0.4.12] - 2026-09-11

- Separate editor workspaces for parallel / multi-repo agent work: `issue-flow agent open-workspace`, design guide, cycle skill wiring. (#253)

## [0.4.11] - 2026-09-11

- **`/iflow-capture` for issues; `/iflow-init` for the harness (#241).** Issue capture moves to `/iflow-capture` (matches `issue-flow agent capture`). `/iflow-init` is now off-path harness cold-start / check (guides `issue-flow init` / `update`); it never pulls GitHub issues. Lifecycle stage id is `capture` (`STAGE_INIT` kept as a back-compat alias). No one-release dual-meaning alias — same prune-on-update stance as `iflow-start` → `iflow-build` (#183).
- **Linked GitHub sub-issues via `/iflow-split` (#12).** Confirm-gated split of one over-large issue into 2–5 flat children, linked as native sub-issues; `issue-flow agent sub-issue-add` sends integer JSON via `--input`. Pick / issue / plan offer split or epic and never auto-create.
- **Doctor flags un-scaffolded editors (#237).** `issue-flow doctor` (and `/iflow-doctor`) now emit a `missing_editor_scaffold` INFO finding when an editor config dir exists on disk (e.g. `.claude/` from opening the project in Claude Code) but has no issue-flow scaffold, so its `/iflow-*` commands never appear. Suggests `issue-flow update --editor <id>`. Skipped when `ISSUEFLOW_AGENT_DIR` overrides the layout.
- **README badges (#231).** PyPI version, Read the Docs, and Pepy downloads badges under the title.
- **Cleanup configurable (#233).** Soften `remind_cleanup` to remind-only (never auto-run); gate leftover workflow/auto nudges; add `cleanup_include_github` for Phase B default with `no github` / `local only` override.
- Iflow in epics. (#210)
- **Cleanup can finally prune squash-merged branches (#243).** `/iflow-cleanup` promised to delete branches "including squash-merges via `git cherry`" with `git branch -d`, but `-d` tests *reachability* while `git cherry` proves *patch equivalence* — so in a squash-merging repo it refused every landed branch and pruned nothing while reporting success. New read-only `issue-flow agent local-branches` classifies locals as `reachable` / `squash_landed` / `merged_pr_divergent` / `unique_work` / `skipped` with a tip SHA on each entry, and Phase A splits in two: `-d` on reachable branches under the old confirm, `-D` on provably-landed ones only behind a second confirm that lists names, tip SHAs, and the divergent branches' unique commits (recover with `git branch <name> <tip>`). A merged PR whose commits still differ counts as landed only when no unique commit is *newer* than the merge, so work pushed after a merge is never offered for deletion. Branches with unique work are never deletable, and the yolo/cycle/auto chains still never force-delete.
- **Changelog conflicts no longer stop a close (#240).** New `issue-flow agent sync-branch` syncs the issue branch with `origin/<default>` before push (a plain `git pull --ff-only` on the issue branch could never pick up default-branch commits, so PRs only failed later as `mergeable: CONFLICTING`). A conflict confined to `HISTORY.md`, where both sides only add `## [Unreleased]` bullets, is resolved by keeping them all with the in-flight bullet last (new `issue_flow.history` resolver); every other conflict aborts the rebase, leaves the branch untouched, and stops the flow. Close force-with-leases a rebased branch and retries a `CONFLICTING` merge once (never `--admin`, never skipping CI); `/iflow-cycle` step 6b no longer halts a batch over a changelog-only refusal.
- **Guided setup for new and novice users (#246).** New `/iflow-setup` surface walks a first-time user from an empty folder to a working project. The read-only `issue-flow agent setup-status [--json]` reports the facts — `uv` / `git` / `gh` on `PATH`, whether the directory is its *own* git work tree (`git rev-parse` walks up, so a bare folder nested in another repo used to look initialized), GitHub auth, `pyproject.toml`, and scaffold presence — as an ordered blocker list with per-platform install hints; the agent then fixes them one at a time behind confirms, running `uv init` / `git init` / `gh repo create` when asked but never `gh auth login` or a tool install. New `--mode novice` installs only the guided lifecycle plus the safety nets (no hands-off, batch, or decomposition surfaces), seeds a confirm-everything `config.toml`, and implies `skill_level = "basic"`. Rendered rules are now membership-gated, so a restricted mode never advertises a command it did not install. Adds `docs/getting-started.md`.
- **Ops / no-PR path (#251).** New `/iflow-ops` and `/iflow-close ops` (`nopr`/`no-pr`) finish staging→prod-style work without a PR; `ops_label` (default `ops`) routes via `/iflow-pick` when `label_flows` is on (ops beats yolo). Product-code dirty trees and unique product commits are refused.


## [0.4.9] - 2026-07-30

- **Release docs + ship 0.4.9 (#224).** Refresh `docs/developing.md` release playbook (`uv version --bump`, HISTORY promote, post-merge `gh release create`).
- **Pick by GitHub label (#228).** `/iflow-pick label:<L>` hard-filters the shortlist (`gh issue list --label`); soft hints stay bias-only; docs cross-link `/iflow-cycle label:<L>`.
- **Doctor leftovers default-commit (#218).** After `/iflow-doctor` repair (and at `/iflow-pick` Phase 2), treat issueflows-only dirty trees as a recommended housekeeping commit; `preflight --json` exposes `dirty_paths` / `issueflows_only`.
- **`auto_plan` / `auto_build` handoff knobs (#219).** Default true: pick confirm chains to `/iflow-plan`, plan Accept chains to `/iflow-build`; one-shot skips `noplan` / `nobuild`. Independent of `auto_close`.
- **`gh-ci` skill for CI wait commands (#220).** Model-invoked cheatsheet (`gh pr checks` / `--watch`, `gh run list` / `gh run watch` fallback) plus close/rules/docs pointers; keeps #172 primacy.
- **Opt-in essential tests for pytest (#213).** Knobs `essential_tests` / `test_runner` / `essential_marker` / `essential_review`; design doc + test registry seeds; close/build/doctor skill hooks.

## [0.4.8] - 2026-07-26

- **Opt-in `auto_graphify_on_plan` (#214).** When true, `/iflow-plan` runs `issue-flow graphify` (AST `update`) before prior-art discovery; missing/failing graphify notes and continues. Default false; coexists with soft `suggest_graphify`.
- **UTF-8 decode in gitutils + `gh repo view` guidance (#216).**

## [0.4.7] - 2026-07-24

- `/iflow-auto` next-epoch gate (advance only when stage clear; `epoch_gated`). (#204)
- `/iflow-auto` loop budget control (re-queue + stop-and-ask: accept / grant / abort). (#203)
- `/iflow-auto` adversarial inter-epoch review (`review`; reopen/create + auto_status outcomes). (#202)
- Stage 1 advanced auto mode tests/docs coverage (`/iflow-auto`, knobs, Goal/Model markers). (#195)
- `/iflow-auto` orchestrator skill skeleton (cycle stage, `auto_status.md`, stub adversarial). (#194)
- Epic plan Goal/Model markers in epicplan + /iflow-epic publish bodies. (#193)
- Config knob `auto_adversarial_loops` for /iflow-auto loop budget. (#192)
- Design doc for advanced auto mode contract. (#191)

- Create pull request early. (#99)
- **Uniform `-C` / `--project-dir` on leftover `agent` commands (#211).** `sweep`, `state`, `preflight`, `switchback`, `branches`, `version-plan`, `audit`, and `repair` accept `-C` like `capture`, so multi-root skill recipes stop failing with `No such option: -C`.


## [0.4.5] - 2026-07-20

- **GitHub remote branch audit in `/iflow-cleanup` (#163).** Opt-in `include GitHub` Phase B classifies `origin/*` remotes; `issue-flow agent branches` returns JSON; second confirm for remote deletes and optional findings issue.
- **Changelog timing (#171).** Default `confirm_changelog_update` to false so HISTORY lands in the close/PR commit; decline blocks close; forbid post-merge changelog offers.
- **Rename `/iflow-start` → `/iflow-build` (#183).** Post-plan implement step renamed; `agent state` stage is `build`; old scaffolds pruned on `issue-flow update`. Hard cut (no `iflow start` alias).
- Add `/iflow-issue` to create one well-specified normal GitHub issue (optional branch + `/iflow-init`; epic-anchor mode). (#181)
- **More config settings (#182).** Add skill-behaviour knobs (`remind_cleanup`, `suggest_graphify`, `auto_switchback`, `auto_close`, `confirm_version_bump`, `confirm_changelog_update`, `pr_merge_method`, `cycle_max_issues`, `ruff_autofix`) baked at `issue-flow update`, with docs and naming consistency.
- **Review docs (#179).** Document epics, cycles, and reviews with examples in the scaffolded workflow doc, site home recipes, README off-path lists, and config cross-links; patch release.

- **Auto-process all yolo issues (#175).** `/iflow-cycle yolo` aliases `label:<yolo_label>`; documents sequential merge-to-default conflict stance; `/iflow-review` hints the batch path.

- **Skill for reviewing and labelling issues (#174).** Off-path `/iflow-review` (v1: yolo) with `agent label-candidates` / `label-apply`; queue detection honours configured `yolo_label`.

- **List and watch GitHub in `/iflow-close` (#172).** Prefer `gh pr list` before create and `gh pr checks` for CI; yolo watches checks (configurable `checks_watch_minutes`, default 15) then retries merge, with `--auto` as last resort.

- **Opt-in Linguist `.gitattributes` (#168).** Config-gated managed `.gitattributes` block (`linguist_attributes`, default off) so `init`/`update` keep GitHub Linguist focused on library source; dogfooded in this repo.

- **Sync label bootstrap (#166).** Auto-create missing managed `status:*` labels before `issue-flow sync --apply` (`bootstrap_labels` defaults true); fixes the dogfood `issueflow-sync` GitHub Actions workflow failing with `status:solved` not found.

- **Dirty `.issueflows/` doctor CLI + `/iflow-doctor` (#47).** Define machine-checkable dirty conditions in `tracking.audit_issueflows()`, expose `issue-flow doctor` / `agent audit` for read-only health checks, `doctor --fix` / `agent repair` for safe repairs (mkdir missing tree folders + sweep non-focus groups), scaffold the off-path `/iflow-doctor` skill/command, and document the contract in `dirty-issueflows.md`.

- **Docs site iPhone fixes (#162).** Point the Zensical theme logo at the committed blue SVG, add a favicon, drop instant navigation (Safari blank-page workaround), add mobile overflow CSS for wide CLI blocks/tables, and rewrap the CLI synopsis.

- **Multi-editor canonical store and convert CLI (#23).** Phase 1 for mixed-editor teams: team-committed `.issueflows/agent/` skill snapshots, `issue-flow convert --to <editor|canonical>` (with `--prune-other` / `--gitignore`), `init --canonical`, shared scaffold logic in `surfaces.py`, and `console_io` so `workspace update --json` stays machine-readable. Git-hook automation deferred to follow-up.

- **GitHub Actions sync (#102).** New `issue-flow sync` command (dry-run by default, `--apply` pushes via `gh`) maps `.issueflows/` folder placement (`01-current` / `02-partly-solved` / `03-solved`) to managed `status:*` labels on GitHub (one-way; unrelated labels preserved). Configurable via `[issueflow.sync]` in `config.toml`. Ships a reusable `workflow_call` workflow (`.github/workflows/issue-flow-sync.yml`) plus a dogfood caller on this repo; README documents enablement and label bootstrap.

- **Workspace-wide scaffold refresh (#158).** New `issue-flow workspace update` walks up for `issueflow-workspace.toml` and runs `issue-flow update` in every scaffolded member repo — one dependency check up front, per-member failures don't abort the rest, and `--json` reports per-member outcomes. The multi-repo design doc now points at the batch command; per-repo `issue-flow update` remains valid for single members.

## [0.4.4] - 2026-07-12

- **Experimental parallel cycle dispatch (#143).** Final slice of the cycling-mode epic (#145): `/iflow-cycle parallel:<n>` may run **provably independent** issues concurrently when the harness supports background execution — the sequential cycle remains the default and is never weakened to enable it. Only issues in `agent queue`'s `independent` set (no dependency relation to any other queue member) qualify; each runs in its own `git worktree`; **merges are serialized** by the coordinating session (rebase/retry on refusal); and shared files — chiefly `HISTORY.md` — are written **only by the coordinator in merge order**, never concurrently. If background execution can't be confirmed, the skill refuses `parallel:<n>` and runs sequentially. A new `parallel-cycle.md` design note (scaffolded with the standard cycle surface) records the constraints and per-harness notes, since editor capabilities move fast. Cross-repo parallel cycles remain out of scope.

- **Cycle resumability + failure policy (#142).** Stage 2 of the cycling-mode epic (#145) makes `/iflow-cycle` survivable. The cycle now writes a durable `cycle_status.md` (the confirmed queue as a checklist, the `onfail` policy, timestamps, per-issue outcomes) under `01-current-issues/`, updated as the loop runs and archived to `03-solved-issues/` when it finishes — so an interrupted run is never lost. **`/iflow-cycle resume`** picks up the remaining issues, re-verifying each is still open/unblocked via `agent queue` (state can move while paused) and **without** re-asking the original consolidated confirm for unchanged items. A **failure policy** token selects behaviour on a stop condition: `onfail:stop` (default) halts the cycle clean on the default branch; `onfail:skip` parks the failed issue via the `/iflow-pause` conventions and continues. `issue-flow status` (and `/iflow-status`) now report an in-flight cycle (`cycle_active`) when the state file is present.
- **Epic awareness in `/iflow-pick` + cleanup stage gate (#139).** Stage 2 of the staged-planning epic (#144) closes the navigation loop. `/iflow-pick` now sources an **active epic's current-stage unblocked issues** as a candidate tier (between parked work and the general GitHub list), using `issue-flow agent epic-status <N> --json`'s `next_candidates` as the fast path, so an epic advances stage by stage instead of stalling. `/iflow-cleanup` gains an **epic stage gate**: when the just-merged issue was the last open one in its stage (detected via a `- Published: #<N>` line in an `epic<M>_plan.md` and confirmed with `agent epic-status`), it **offers** — never automatically — to post a stage-summary comment on the anchor issue and run `/iflow-epic <M> publish` for the next stage. Publishing and commenting stay the user's explicit call.
- **Developer docs: dedupe mode section in developing.md (#153).** Replace duplicated user-facing "Scaffolding modes" content with a slim "Working on scaffolding modes" contributor section pointing to configuration.md; keep modes.toml/modes.py and template-gating notes for package maintainers.
- **Documentation site logo (#151).** Wire the logo into the Zensical docs theme via `zensical.toml`; the header uses `docs/static/images/logo-light-right-color.svg` (SVG variants also committed under `docs/static/images/`).
- **New `/iflow-cycle` surface — hands-off batch processing (#141).** First runnable slice of the cycling-mode epic (#145): `/iflow-cycle <queue-spec>` (skill + command twin, standard mode only, off-path) processes **many issues in a row** under a single up-front confirmation — the batch equivalent of `/iflow-yolo`. It resolves the queue via `issue-flow agent queue` (explicit numbers, `label:<L>`, or `epic <N> [stage <k>]`), then runs each issue through the yolo chain **verbatim** (every safeguard stays a stop condition, never a skipped guard). A documented **strictly-necessary-input rule** limits interruptions to unfixable failures, refused merges / non-fast-forward pulls, ambiguous or not-actually-small specs, and anything outside the confirmed queue; the default failure policy **stops the whole cycle** on the first such condition and leaves the repo clean on the default branch. A safety cap (10) guards against runaway unattended runs.
- **Restore lost epic-skill template changes from the #147/#148 stacked squash-merge.** The GitHub squash-merges of the stacked epic PRs dropped #137's and #138's edits to the `iflow-epic` skill/command templates (the `## Action: publish` section and the `agent epic-status` CLI fast-path note): those squash commits captured only the tracking `.md` files, computing their diffs against a base where the code already appeared applied. This restores the template edits (and the reworked contract tests) so the shipped `/iflow-epic` skill matches its already-merged CLI (`agent epic-status`) and its changelog entries.
- **New `issue-flow agent queue` command (#140).** The deterministic groundwork for cycling mode (epic #145): a new `queueplan` module parses `Depends on #N` / `Blocked by #N` lines (marker lines only, so prose refs never create edges), Kahn-toposorts the queue with numeric tie-breaks for determinism, and flags `blocked` (open dependency outside the queue), `skipped_closed`, and `independent` (no dependency relation in either direction to any other member — the parallel-safe signal for a later stage); dependency cycles are reported and never silently broken. `agent queue [N ...] [--label L] [--epic N] [--json]` resolves exactly one source (the `--epic` source reuses the `epicplan` parser and the current stage's published specs), refuses a partial fetch on the explicit-numbers source so a typo never shrinks the queue, and adds `gitutils.gh_issue_meta()` / `gh_issue_list_meta()`. Read-only — nothing is executed. `/iflow-cycle` (#141) consumes this.
- **New `issue-flow agent epic-status` command (#138).** The deterministic half of epic navigation: a new `epicplan` module parses `epic<N>_plan.md` (the contract `/iflow-epic` writes — stages, `### Issue:` specs, `Depends on:` / `yolo:` / `Published: #<M>` lines, placeholders folded onto published numbers, `## Later` ignored), and `agent epic-status <N> [--local] [--json]` cross-references published issue states via a new `gitutils.gh_issue_state()`: stages with per-issue state (`unpublished`/`open`/`closed`/`unknown`) and blockers, the current stage, and the next open, unblocked candidates. Read-only; a missing `gh` degrades to `unknown` states instead of failing. The epic skill and command offer it as their CLI fast path.
- **Epic publishing (#137).** `/iflow-epic <N> publish [stage <k>]` turns a `Status: confirmed` epic plan into real GitHub issues, stage by stage: dry-run listing, then one consolidated confirm, then `gh issue create` per unpublished spec in dependency order (yolo label applied only when the recorded judgment says yes *and* the label exists; `stage <j> issue <k>` placeholders resolved to real numbers where published), `- Published: #<M>` recorded back into the plan (idempotent re-runs skip published specs), and a `- [ ] #<M>` task list appended to the anchor issue (append/patch only — user body text is never rewritten). Drafting remains write-free on GitHub.
- **New `/iflow-epic` surface + `05-epics/` scaffold, draft-only (#136).** First slice of the staged-planning epic (#144): planning a change too large for one issue now has a home. `/iflow-epic <N>` (skill + command twin, standard mode only, off-path) drafts `.issueflows/05-epics/epic<N>_plan.md` anchored to GitHub issue `<N>`: Goal / Constraints / sequential stages, each stage holding manageable issue specs (self-contained spec paragraph, explicit `Depends on:` lines with `stage <j> issue <k>` placeholders for unpublished issues, and a per-issue yolo-fitness judgment), with sizing rules (one issue = one branch = one PR) and stage discipline (detail 2–3 stages, sketch the rest). Strictly **draft-only**: publishing the confirmed plan to GitHub issues is the next slice (#137). `init`/`update` now create the `05-epics/` folder; the dispatcher and rules enumerate the new surface as off-path.

## [0.4.3] - 2026-07-10

- **New `issue-flow agent version-plan` command (#133).** The deterministic fast path for the release-strategy work in #125: detects the strategy from `pyproject.toml` (static `[project] version` → uv; `dynamic = ["version"]` + setuptools-scm/hatch-vcs/versioningit → git tag), reads the current version (static field or latest reachable tag via new `gitutils.latest_tag()`), and applies the PEP 440 bump arithmetic in the new `versionplan` module (same level table and pre-release-aware default as the skill; combined levels in canonical order; forward-only pre-release channels; tag style preserved). Read-only by design — it prints the exact commands (`uv version --bump …`, or `git tag` / `gh release create` for tag projects, flagged "after the PR merges") and never edits files or creates tags. The `iflow-version-bump` skill offers it as its CLI fast path; a filled `this-project.md` release section is reported (`brief_release_section`) and still wins over detection.
- **Release-strategy-aware version bump (#125).** `iflow-version-bump` no longer assumes a static `[project] version`: it resolves the project's **release strategy** first — the new "Release & version bump" section of `this-project.md` (user-owned, always wins), else detection from `pyproject.toml` (`dynamic = ["version"]` + setuptools-scm/hatch-vcs/versioningit → **git-tag derived**; static version → the unchanged uv path). For tag-derived projects the bump becomes a **planned tag** computed from the latest tag with the same level table: `/iflow-close` edits nothing, promotes the changelog with the planned version, and the tag is created **after the merge** (via `/iflow-cleanup`'s consolidated confirm, or the yolo close's post-merge step) — never on the issue branch, where a squash merge would orphan it. The skill also records a discovered/clarified strategy back into `this-project.md` so it is only rediscovered once; new starter briefs ship the section pre-scaffolded.

## [0.4.2] - 2026-07-10

- **Workspace registry with default repo (#126).** Multi-repo workspaces can now declare a **default ("parent") member** in a workspace-root `issueflow-workspace.toml`, created with the new `issue-flow workspace init [--default <member>]` command (members auto-discovered; a default that is not a scaffolded member is refused). `issue-flow agent resolve` reports the workspace context (`workspace_root`, `workspace_default`, `workspace_members`) and, when no scaffold is found walking up, falls back to the default member (`resolved_via_workspace_default: true`) — replacing only the final "stop and ask" step; explicit `root:`/`repo:` hints, the nearest scaffold, and the branch heuristic all still win. Scaffolded resolution contracts and the multi-repo design doc are updated; a single shared `.issueflows/` folder stays deliberately unsupported (per-repo issue numbering, per-repo lifecycle, archive recovery via each repo's git history).

- **Test hardening: archive folder safety + template↔CLI consistency.** A regression test now pins `/iflow-archive`'s safety contract: `issue-flow agent archive` deletes only the chosen `issue<N>_*` groups inside `03-solved-issues/` — sibling folders (`00-tools/`, `04-designs-and-guides/`, `01-current-issues/`) survive untouched even when they contain issue-pattern filenames, and so does the dated summary file. New `tests/test_template_cli_consistency.py` parses every packaged template for `issue-flow agent <cmd>` and backticked `issue-flow <cmd>` references and asserts each is a real Typer command, so a renamed or removed CLI command can no longer leave scaffolded skills pointing at something that doesn't exist.
- **Documentation site (Zensical + Read the Docs).** The `docs/` pages are now a proper documentation site built with [Zensical](https://zensical.org) (config in `zensical.toml`, new landing page `docs/index.md`, changelog page embedding `HISTORY.md` via pymdownx snippets) and published on Read the Docs via `.readthedocs.yaml` (build.jobs recipe from the official RTD guide). Build locally with `uv run zensical build` / `serve`; zensical lives in a new `docs` dependency group.
- **New `issue-flow agent switchback` command.** The mechanical "switch back when safe" half of `/iflow-close` now has a deterministic CLI fast path: it refuses (exit 1, listing the dirty paths) while the working tree is dirty, otherwise runs `git switch <default>` followed by `git pull --ff-only`, surfacing (never forcing) a refused fast-forward. Backed by new `gitutils.dirty_paths()` / `switch_branch()` / `pull_ff_only()` helpers; the `iflow-close` skill and command templates prefer it and keep the manual steps as fallback. Branch deletion still belongs to `/iflow-cleanup`.
- **Python 3.11+ support.** `requires-python` relaxed from `>=3.13` to `>=3.11` (nothing in the codebase needs newer than `tomllib`); CI now tests 3.11 / 3.12 / 3.13. Development stays pinned to 3.13 via `.python-version`.
- **README slimmed down.** The deep-dive sections moved to `docs/cli.md`, `docs/configuration.md`, `docs/editors.md`, and `docs/graphify.md`; the README keeps the pitch, install, quick start, and a CLI overview. This also adds the previously missing **Skill levels** documentation (the old README linked to a `#skill-levels` section that didn't exist).
- **Repo hygiene.** `graphify-out/graph.html` and `graphify-out/graph.json` (multi-MB, fully regenerated on every graphify run) are no longer tracked in git; `GRAPH_REPORT.md` stays tracked because the scaffolded skills read it.
- **Slash-less iflow chat invocation (#118).** Users can type `iflow plan`, `iflow pick`, and other lifecycle commands in chat (space-separated) when `/` and `@` are awkward on their keyboard; always-on rules map chat aliases to lifecycle skills. Hyphen (`iflow-plan`) and slash (`/iflow-plan`) forms remain supported. Lifecycle skill templates and `docs/issue-workflow.md` document the space form first.
- **Multi-root workspace support, Phase 1 (#67).** New `issue-flow agent resolve` discovers the project root, explicit `owner/repo`, branch context, and sibling scaffolds; lifecycle skills/commands include a shared resolution contract (`git -C`, always `gh --repo`). Cursor `issueflow-rules.mdc` is path-scoped (`alwaysApply: false`, `globs: ["**/*"]`) so sibling repos in one editor workspace no longer merge always-on rules. Adds `src/issue_flow/project.py`, design doc `multi-repo-workspaces.md`, and README/workflow guidance. Workspace registry, cross-repo linked issues, and multi-repo status dashboard deferred to follow-ups.
- **Step model directives (#113).** Lifecycle skills and command twins now carry an advisory `### MODEL & EXECUTION DIRECTIVE` section (`economy` vs `reasoning`) baked at `issue-flow update`. Packaged defaults live in `step_profiles.toml`; projects override per stem via `[issueflow.step_profiles]` and toggle with `step_directives`, `model_label_flows`, `deep_model_label`, and `fast_model_label` under `[issueflow]` (with env fallbacks). `/iflow-pick` can announce label-based session profile hints when `model_label_flows` is enabled.
- **Iterative `/iflow-fix` polish (#114).** `/iflow-start` and `/iflow-close` (plus the advanced `python-quality-tools.md` design doc) now nudge agents to run `ruff check --fix` and `ruff format` when ruff is already in the project. README also documents `/iflow-archive` and `issue-flow agent archive` (#84).
- Added a README Acknowledgements row crediting [mattpocock/skills](https://github.com/mattpocock/skills) as the source of the bundled `grill-me` Agent Skill. (#108)
- Align issues with plan. (#85)
- **Label-driven yolo flow (#106).** Issue labels can now select the flow: when `/iflow-pick` picks an issue carrying the (configurable) yolo label, it routes it through `/iflow-yolo` with one combined confirmation. Controlled by two new `[issueflow]` keys in `.issueflows/config.toml` — `label_flows` (default `true`) and `yolo_label` (default `"yolo"`), with `ISSUEFLOW_LABEL_FLOWS` / `ISSUEFLOW_YOLO_LABEL` env fallbacks; `issue-flow config add` now writes all six keys. The yolo chain also closes the loop: a new `yolo` token on `/iflow-close` writes the changelog bullet without a confirm prompt, merges the PR via `gh pr merge --squash` (`--squash --auto` fallback when blocked), then switches back to the default branch and pulls. Branch deletion still belongs to `/iflow-cleanup`.
- **New `--version` flag (#104).** `issue-flow --version` prints the installed package version (read from package metadata) and exits, implemented as an eager option on the root Typer callback. Landed via an interactive `/iflow-fix` session.
- **New `/iflow-archive` command + `agent archive` CLI (#84).** A new off-path, destructive-but-gated workflow surface (command + matching `iflow-archive` skill, included in both the `standard` and `simple` modes) that shrinks a grown `.issueflows/03-solved-issues/` folder: selected `issue<N>_*` groups are summarised into a single dated `YYYY-MM-DD_archived_issues.md` file — whose header records the pre-archive git ref so every original stays recoverable via `git show <ref>:<path>` — and the original files are then deleted. The flow requires a clean working tree, defaults to keeping the 5 most recent solved groups (`keep <K>`, an explicit number list, or `all` override), and deletes nothing before one consolidated confirmation; `/iflow` never auto-dispatches to it. The mechanical deletion has an optional CLI fast path, `issue-flow agent archive <N> ... [--dry-run] [--json]` (backed by `tracking.plan_archive`/`apply_archive` and a new `gitutils.head_sha()`), which refuses the whole run when any requested issue has no solved group; the per-issue summaries stay agent-side per the agentic-CLI design constraints.

## [0.4.2a4] - 2026-07-07

- **Skill version stamp (#121).** Each rendered `SKILL.md` now carries `issue-flow-version: <version>` in YAML frontmatter (the package version at last `issue-flow init` / `issue-flow update`). Compare with `issue-flow --version`; if they differ, re-run `issue-flow update`. Workflow doc updated with the check.

## [0.4.1b3] - 2026-06-28

- **New `issue-flow config add` command (#96).** Adds a `config` CLI sub-app whose `add` command materializes `.issueflows/config.toml` on demand instead of relying on `init --mode` to create it. It writes the three keys issue-flow actually reads from `config.toml` — `mode`, `caveman_default`, `grill_me_default` — seeding each from its `ISSUEFLOW_*` env var / `.env` when set, otherwise the issue-flow default (`standard`, `false`, `false`), into a commented `[issueflow]` table, then prints a short guide for hand-editing it later. The other `ISSUEFLOW_*` settings are environment-only and are deliberately not written there (they would have no effect in `config.toml`). An existing file is left untouched unless `--force`, which upserts the three keys via `tomlkit` while preserving user comments and `[modes.*]` tables; `--json` emits a machine-readable result. Backed by `modes.write_default_config()` and `Settings.seed_config_values()`, documented in the README Configuration section.

## [0.4.1b2] - 2026-06-28

- **New optional `grill-me` planning skill (#32).** `issue-flow init` now scaffolds a `grill-me` Agent Skill — a relentless planning interview adapted from [mattpocock/skills](https://github.com/mattpocock/skills) and tuned to the issue-flow workflow (one question at a time, each with a recommended answer; explore the code/issue instead of asking when answerable; fold the resolved decisions into `issue<N>_plan.md`). Like `caveman` it ships in the `standard` mode (the `simple` mode omits it) and is model-invocable, so it stays dormant until you ask for it ("grill me") and turns off via "stop grilling" / "normal mode". A new opt-in `[issueflow].grill_me_default` key in `.issueflows/config.toml` (default `false`, with an `ISSUEFLOW_GRILL_ME_DEFAULT` env fallback; the persisted value wins so a stray env can't flip it on `update`) makes grilling on by default during planning: when enabled — and the `grill_me` skill is in the active mode — `init` / `update` render an always-on grill-me pointer into the managed rule body (`templates/rules/_body.md.j2`) and a grilling step into the `/iflow-plan` skill. Backed by `modes.read_grill_me_default()` and `Settings.resolve_grill_me_default()` (resolution order `config.toml` > env > `false`), a new `grill_me_default` template-context key, and a commented `ISSUEFLOW_GRILL_ME_DEFAULT` hint in the starter `.env`; documented in the README (Modes note + config table) and a new grill-me design guide.
- **New optional `caveman` Agent Skill (#81).** `issue-flow init` now scaffolds a `caveman` skill — a terse, token-greedy response style adapted from [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) (full intensity only, English only) — as part of the `standard` mode (the `simple` mode omits it). It is model-invocable, so it stays dormant until you ask for it ("caveman" / "token greedy") and turns off via "stop caveman" / "normal mode"; it is registered as a membership-gated pointer in the `AGENTS.md`/rules managed block (never the always-on ruleset). Also adds a README **Acknowledgements** table crediting upstream projects (caveman, graphify, and the core runtime libraries) and drops the unused `openai` dependency.
- **`/iflow-close` now returns to the default branch when clean (#82).** After opening or updating the PR, `/iflow-close` switches back to the detected default branch when the working tree is clean; pass `stay`, `stay on branch`, `don't switch`, or `dont switch to main` to remain on the issue branch. `/iflow-cleanup` still owns post-merge branch deletion.
- **Cursor scaffolding is now skills-first (#79).** Cursor output uses Agent Skills as the primary slash-menu surface (`.cursor/skills/`) while preserving the always-on `.mdc` rule; generated `.cursor/commands/` files are pruned on update, unrelated user commands are preserved, and the dispatcher skill now lives at `iflow` instead of `iflow-iflow`.
- **BREAKING: Renamed all slash commands from `/issue-*` to `/iflow-*` (#71).** The entire command family is now consistent with the `/iflow` dispatcher as the namespace root: `/issue-pick` → `/iflow-pick`, `/issue-init` → `/iflow-init`, `/issue-plan` → `/iflow-plan`, `/issue-start` → `/iflow-start`, `/issue-pause` → `/iflow-pause`, `/issue-close` → `/iflow-close`, `/issue-cleanup` → `/iflow-cleanup`, `/issue-yolo` → `/iflow-yolo`, `/issue-fix` → `/iflow-fix`, `/issue-status` → `/iflow-status`, `/graphify` → `/iflow-graphify`. Skills renamed from `issueflow-issue-*` to `iflow-*` (removing redundancy), `issueflow-version-bump` → `iflow-version-bump`, `issueflow-history-update` → `iflow-history-update`, `issueflow-graphify` → `iflow-graphify`. Run `issue-flow update` to migrate existing projects; old command files and skill folders are automatically pruned with a summary message.
- **New `/iflow-status` overview command (#20).** A read-only, off-path command (plus matching `iflow-status` skill) that prints a snapshot of where every issue stands: the local tracking state under `.issueflows/` (focus issue with its lifecycle stage via the `/iflow` logic, parked work, solved archive) plus open GitHub issues cross-referenced against the local folders and tagged focus / parked / solved-locally / untracked. Supports `local` (skip the GitHub query) and a hint arg; degrades gracefully when `gh` is unavailable. It writes nothing, moves no files, and `/iflow` never auto-dispatches to it.
- **`issue-flow graphify` now loads the project `.env` (#70).** `run_build` loads `<project_root>/.env` (`override=False`) before shelling out, so LLM API keys defined there (`GEMINI_API_KEY`, etc.) reach the `graphify extract` subprocess — previously they were ignored on this code path and `extract` failed with "no LLM API key found". README updated to document putting the key in `.env`.
- **New `/iflow-fix` interactive iterative-fix command (#54).** An off-path command (plus matching `iflow-fix` skill) for working a stream of small fixes on one long-lived branch: it creates a GitHub issue + `<N>-slug` branch (branching off the default, or asking current-vs-default when already on a branch), then loops over many small fixes — each gets a short inline plan, is implemented only on confirmation, and is recorded as a dated bullet under an `## Iterative fixes log` in `issue<N>_status.md` — and ends with `/iflow-close`. Coexists with `/iflow-pick fix` (the one-shot setup); always creates the issue via `gh` (GitLab not supported); `/iflow` never auto-dispatches to it.
- **Editor-agnostic scaffolding (#62).** `issue-flow init` / `update` now take a repeatable `--editor` / `-e` flag (`cursor` (default), `claude`, `opencode`, `codex`, or `all`) so the workflow can be scaffolded for Claude Code, opencode, and Codex CLI in addition to Cursor. A new `EditorProfile` registry (`src/issue_flow/editors.py`) drives a single shared template tree: Agent Skills are the portable core (emitted for every editor) and `AGENTS.md` is the convergent rules file, written as a non-destructive marker-delimited managed block so a hand-maintained `AGENTS.md` is preserved. Slash commands are emitted only where supported (Codex has none; opencode uses singular `command/`), with `.cursor/rules/issueflow-rules.mdc` (Cursor) and `CLAUDE.md` (Claude) layered on top. The rules body now has a single source of truth (`templates/rules/_body.md.j2`), the workflow doc was renamed `docs/cursor-issue-workflow.md` → `docs/issue-workflow.md`, and "Cursor" wording was neutralized for non-Cursor outputs. New `ISSUEFLOW_EDITOR` env var (default `cursor`); `ISSUEFLOW_AGENT_DIR` still overrides the agent directory when set. graphify auto-registration stays Cursor-only. Default `editor=cursor` keeps existing installs unchanged apart from the doc rename and the added shared `AGENTS.md`.
- **Rules defer to the project's toolchain instead of mandating uv (#58).** The scaffolded rules body (`templates/rules/_body.md.j2`) now tells agents to follow whatever Python toolchain a project already documents, with explicit conda handling (run scripts and `pytest` inside the activated conda env) and uv kept as the default/example; the prescriptive `uv run` phrasing in the `issue-start`/`issue-plan` command + skill templates was softened to match.
- **Doc/naming alignment follow-ups for `/iflow-*` (#75).** Cleaned up stale `issue-*` / `issueflow-issue-*` references left after the command rename: fixed `/iflow-close` and `/iflow-cleanup` mentions in `AGENTS.md`, corrected the scaffold listing in `README.md`, and fixed the "File" column plus a skill row in the workflow doc template (`templates/docs/issue-workflow.md.j2`) and the generated `docs/issue-workflow.md`. Removed the obsolete `docs/cursor-issue-workflow.md` orphan (superseded by `docs/issue-workflow.md`).
- **Project brief scaffold (`this-project.md`) (#53).** `issue-flow init` and `issue-flow update` now create `.issueflows/04-designs-and-guides/this-project.md` when it is missing, giving agents and humans a durable hand-editable project summary for stack, commands, conventions, entry points, and known limitations. Existing briefs are preserved, including under `init --force`, and scaffolded rules/commands/skills now point agents at the brief when present.
- **New scaffolding modes (`--mode`) (#48).** `issue-flow init` now takes a `--mode/-m` flag that selects which workflow surfaces are scaffolded. Two modes ship built in: `standard` (the full workflow, default, fully back-compatible) and `simple` (a markdown-only lifecycle — capture, plan, implement, park, status — with no PR/cleanup/yolo/fix/graphify automation). The chosen mode is persisted to `.issueflows/config.toml` `[issueflow].mode` and honoured by `issue-flow update` (which never changes the mode); switch by re-running `init --mode <id>`, which also prunes the surfaces the new mode drops. Modes are data-driven (packaged `src/issue_flow/modes.toml`; projects can add custom `[modes.<id>]` tables using `all`/`extends`/`add`/`remove`), and templates gate on surface membership (`included_skills`/`included_commands`) rather than the mode id, so new modes and surfaces compose without per-mode conditionals. Resolution order: `--mode` (CLI) > persisted `config.toml` > `ISSUEFLOW_MODE` env > `standard`. Adds a `tomlkit` dependency.
- **Agent-facing CLI commands (#88).** Promotes the most-repeated, deterministic lifecycle mechanics into real subcommands so agents can ask the tool instead of re-deriving state by hand: a top-level `issue-flow status [--local] [--json]` (read-only focus/parked/solved + GitHub cross-ref) plus an `agent` sub-app — `agent state` (focus issue + lifecycle stage + next command), `agent preflight` (default branch, clean/dirty, ahead/behind, stale flag), `agent sweep [--except N] [--dry-run]` (archive issue groups by Done checkbox), and `agent capture N` (`gh issue view` + write `issue<N>_original.md`). All accept `--json` and degrade gracefully when `git`/`gh` is missing. Backed by two new modules — `tracking.py` (the first Python reader of `.issueflows/`: grouping, the `- [x] Done` rule, stage detection, sweep) and `gitutils.py` (best-effort git/gh wrappers, argv-only, never `shell=True`). The `iflow`, `iflow-status`, `iflow-init`, `iflow-start`, and `iflow-plan` command + skill templates now use these as an **optional fast path** with the manual steps kept as a fallback, since the CLI is only present when the user installs `issue-flow`. Untrusted issue titles / branch names are `rich.markup.escape()`d in the text output.
- **Better use of the `00-tools/` folder and status files (#24).** `issue-flow init` / `update` now scaffold a self-describing `00-tools/README.md` toolbox index (never overwritten once present), and the `/iflow-plan` and `/iflow-start` command + skill templates plus the rules body now nudge agents to **check the toolbox before writing a one-off helper** and to **contribute reusable scripts back** with a one-line index entry. `/iflow-start` also **seeds `issue<N>_status.md` up front** (before coding) and keeps it current each iteration, so the status file lives *during* the work instead of only appearing at `/iflow-close`.
- **Version bump supports every uv level with a pre-release-aware default (#24).** The `iflow-version-bump` skill (and the `/iflow-close` token mapping + workflow doc) now document all `uv version --bump` levels — `major`, `minor`, `patch`, `stable`, `alpha`, `beta`, `rc`, `post`, `dev` — instead of just patch/minor/major. A bare `bump` with no level now stays on the current pre-release channel (alpha→alpha, beta→beta, rc→rc, dev→dev) or falls back to `patch` when the version is already stable, so closing an alpha no longer silently jumps to a stable patch.
- **Opt-in always-on `caveman` style via config (#91).** A new `[issueflow].caveman_default` key in `.issueflows/config.toml` (default `false`, with an `ISSUEFLOW_CAVEMAN_DEFAULT` env fallback; the persisted value wins so a stray env can't flip it on `update`) makes the `caveman` response style on by default for a project. When enabled — and the `caveman` skill is part of the active mode — `issue-flow init` / `update` render an *always-on* caveman pointer into the managed rule body (`templates/rules/_body.md.j2`), so the always-applied rule re-arms it every session; drop it for the rest of a session with "stop caveman" / "normal mode", and code/commits/PRs/security/destructive confirmations always stay in normal prose. Backed by `modes.read_caveman_default()` and `Settings.resolve_caveman_default()` (resolution order `config.toml` > env > `false`), a new `caveman_default` template-context key, and a commented `ISSUEFLOW_CAVEMAN_DEFAULT` hint in the starter `.env`; documented in the README (Modes note + config table) and the caveman design guide. Default behavior is unchanged (still off by default).

## [0.3.2] - 2026-06-06

- **New `/issue-pick` front-door command (#63).** A pre-`/issue-init` command (plus matching `issueflow-issue-pick` skill) that helps choose the next issue: parked work in `02-partly-solved-issues/` first, otherwise open GitHub issues ranked by milestone, labels, and topical similarity to recently solved work; `fix` creates a new "general fixes" issue each time. It then requires a clean tree, creates the `<N>-slug` branch off the default, runs `/issue-init`, and asks before handing off to `/issue-plan`. Off-path — `/iflow` never auto-dispatches to it. Automated sub-issue breakdown of over-large issues is intentionally deferred to a follow-up (Phase B).
- **Rename `build` → `graphify` (#56).** The graph-rebuild surface is now `/graphify` (slash command), `issueflow-graphify` (skill), and `issue-flow graphify` (CLI subcommand) — the old `build` names are gone. Pure rename, no behavior change; internal helpers keep their "build the graph" names.
- `/issue-init` now renames the chat/agent tab to reflect the issue topic, on the form "Issue <number> <short description>" (e.g. "Issue 74 cell info"). (#55)
- **`/issue-plan` prior-art discovery (#57).** New step 1.75 checklist: optional graphify skim of `GRAPH_REPORT.md`, grep for adjacent helpers, record findings under `### Prior art` in plan Constraints (or note none found); strong overlaps become Open questions. `/issue-start` reads that sub-section before new modules; `/issue-yolo` may abbreviate to grep-only for trivial runs. Matching updates to the `issueflow-issue-plan` skill, workflow doc, and templating tests.
- `/issue-init` now fetches GitHub issue comments and writes a curated "Comments (curated summary)" section into `issue<N>_original.md` (later comments win over earlier ones). New `issueflow-issue-comments` skill documents the triage rules (three buckets, noise filtering, edge cases). (#45)
- **Optional graphify integration (#49).** New `issue-flow graphify` CLI and `/graphify` slash command (plus matching `/issueflow-graphify` skill) wrap the [graphify](https://graphify.net) CLI. `issue-flow init` / `update` auto-run `graphify cursor install` when `graphify` is on PATH and otherwise print install hints — including PATH-orphan detection that surfaces "found at `<path>` but not on PATH" when the user installed `graphifyy` but uv's bin directory has not been added to PATH yet. The scaffolded rules and `/issue-start` / `/issue-close` point agents at `graphify-out/GRAPH_REPORT.md` when present so they can navigate by graph instead of grepping. Graphify is treated like `git` / `gh` — install standalone with `uv tool install graphifyy`, no Python extra (an `[graphify]` extra or `uv tool install issue-flow --with graphifyy` would leave the `graphify` CLI off PATH).

## [0.2.3] - 2026-04-19

- **Dependency awareness at install time (#18).** A new `Prerequisites` section in the README documents the external CLI tools the scaffolded workflow shells out to (`git`, `gh` — with install hints per OS and a `gh auth login` reminder), and `issue-flow init` / `issue-flow update` now run a `shutil.which`-based dependency check up front. If anything is missing, the CLI prints the install hints and asks for confirmation before continuing. The prompt is auto-skipped on non-TTY stdin (CI) and can be bypassed explicitly with `--skip-dep-check`.
- `issue-flow init` now creates or extends a project `.env` with `ISSUEFLOW_*` hints (#35).
- Rename `ISSUEFLOW_CURSOR_DIR` to the more tool-agnostic `ISSUEFLOW_AGENT_DIR` (#36).
- `/issue-close` flags unrelated uncommitted changes and reminds about the issue branch after the PR is opened (#37).
- Branch and folder hygiene added to `/issue-init`, `/issue-start`, and `/issue-close`: non-destructive preflight reporting of current branch, ahead/behind counts, and working-tree state; automatic sweep of stale entries in `.issueflows/01-current-issues/` based on the `- [x] Done` marker in status files (#38, addresses #31).
- **Expanded slash-command lifecycle (#39).** Four new commands — `/issue-plan`, `/issue-pause`, `/issue-cleanup`, `/issue-yolo` — plus matching Agent Skills.
  - `/issue-plan` writes a structured `issue<N>_plan.md` (Goal, Constraints, Approach, Files to touch, Test strategy, Open questions) and requires explicit user confirmation before any code is touched. The planning step was removed from `/issue-start` (**breaking**); `/issue-start` now reads the plan file and offers to run `/issue-plan` first if it is missing (with a "proceed without plan" escape hatch for trivial work).
  - `/issue-pause` parks work mid-stream: updates the status file's **Remaining work** section, moves the issue group to `.issueflows/02-partly-solved-issues/`, and optionally makes a WIP commit and/or switches back to the default branch under a single consolidated confirm.
  - `/issue-cleanup` now owns post-merge branch hygiene (detect merge via `gh pr view`, consolidated single confirm, `git branch -d` on every local branch reachable from `origin/<default>` — never `-D`). This logic was removed from `/issue-close` step 7 (**breaking**); `/issue-close` now points users at `/issue-cleanup` after the PR merges.
  - `/issue-yolo` chains `init → plan → start → close` for small, low-risk issues with up-front safeguards (refuses on default branch, refuses with dirty unrelated changes, requires `uv run pytest` to pass, single consolidated confirm). Never chains `/issue-cleanup`.
  - **Quick start `/iflow` smart dispatcher.** Inspects the focus issue (a branch-derived `N` from an `<N>-<slug>` branch is authoritative — it wins even when `issue<N>_*` files don't exist yet or unrelated groups sit in `.issueflows/01-current-issues/`; otherwise falls back to the single group in `01-`, else asks) and dispatches to `/issue-init`, `/issue-plan`, `/issue-start`, or `/issue-close` based on which files exist and whether the status file is marked `- [x] Done`. Warns up front when the focus issue is archived under `02-partly-solved-issues/` or `03-solved-issues/` so the user knows `/issue-init`'s archived-issue guard will ask for an explicit re-open confirmation. Forwards trailing args verbatim. Never auto-dispatches to `/issue-pause`, `/issue-cleanup`, or `/issue-yolo` — those stay explicit.
- **`/issue-close` now updates `HISTORY.md` (#15).** New step between the version bump and issue-folder housekeeping, driven by a new `issueflow-history-update` Agent Skill. Appends a bullet to `## [Unreleased]` on a regular close, and on `/issue-close bump <level>` promotes `## [Unreleased]` to `## [<new_version>] - <YYYY-MM-DD>` with a fresh empty `## [Unreleased]` above it. Opt-out via `nohistory`; override the bullet summary with `log "..."`. New config knob `ISSUEFLOW_HISTORY_FILE` (default `HISTORY.md`) lets projects point at `CHANGELOG.md` or similar.
- **New `04-designs-and-guides/` folder (#26).** `.issueflows/04-designs-and-guides/` gives projects a durable home for long-lived design docs, design decisions, and agreed good-practices. `issue-flow init` creates it; `issue-flow update` recreates it only if missing and never overwrites user files inside it. The issueflow rule file documents its purpose, and `/issue-plan`, `/issue-start`, `/issue-close`, `/iflow`, and `/issue-yolo` now read from and/or contribute to the folder during issue work.

## [0.2.2] - 2026-04-17

- `issue-flow init` now creates or extends `.env` with `ISSUEFLOW_*` hints so downstream tools pick up the same config (#34).
- Cursor Agent Skills (`issueflow-issue-init`, `issueflow-issue-start`, `issueflow-issue-close`, `issueflow-version-bump`) are scaffolded into `.cursor/skills/` by `init` / `update` (#28).
- `/issue-close` gained an optional `uv version --bump` step and a local scaffold script so contributors can preview template changes without reinstalling (#27, #30).
- `issue-flow update` now handles already-initialized projects more safely (#29).

## [0.2.1.post2] - 2026-04-16

- Packaging / metadata fix-up (no user-facing changes).

## [0.2.1.post1] - 2026-04-16

- Packaging / metadata fix-up (no user-facing changes).

## [0.2.1] - 2026-04-16

- Optional version-bump step in `/issue-close` (first cut) and 0.2.1 release plumbing (#11).
- Streamlined `/issue-init` guidance for issue body text and newline handling (#9).

## [0.2.0] - 2026-04-15

- Added Agent Skills scaffold for `issue-flow init` / `update` so Cursor can invoke the workflow on demand via `/issueflow-issue-*` and `@issueflow-version-bump` (#8).

## [0.1.4] - 2026-04-15

- New `issue-flow update` command and safer re-init messaging when a scaffold already exists (#5).
- Version bump plumbing (#6).

## [0.1.3] - 2026-04-15

- Packaging / metadata fix-up (no user-facing changes).

## [0.1.2] - 2026-04-15

- `/issue-init` can be run with no arguments: when the current branch matches `<N>-<slug>`, it offers to use issue `#N` (#3).

## [0.1.1] - 2026-04-04

- Ensure `.gitkeep` files are created in every `.issueflows/` subdirectory so empty folders are preserved in git.
- Project metadata polish and initial CI workflow for PyPI publishing.

## [0.1.0] - 2026-04-03

- Initial release: `issue-flow` CLI with `init`, Jinja2 templates for `/issue-init`, `/issue-start`, and `/issue-close` slash commands, and the `.issueflows/` directory scaffold.
