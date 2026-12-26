# Test registry

Living index of notable tests for the optional **essential tests** paradigm
(see [essential-tests.md](./essential-tests.md)). Seeded once by issue-flow;
**never overwritten** on `issue-flow update` — agents and humans grow the table.

When `[issueflow].essential_tests` is true, `/iflow-close` / `/iflow-build`
(per `essential_review`) should add or update rows for tests **touched by the
current issue**. `/iflow-doctor` may audit the whole suite against this table.

| Test (node id or path::name) | Essential? | Always? | Code under test | Issue | Notes / demote? |
| --- | --- | --- | --- | --- | --- |
| `tests/test_workspace_actions.py` (module) | yes | yes | `run_workspace_status` / `_doctor` / `_dirty` / `_git_status` / `_git_fetch`, `iter_workspace_members` | #318 / #381 | Fast fan-out contract |
| `tests/test_project.py::test_iter_workspace_members_dedupes_and_walks_up` | yes | yes | `project.iter_workspace_members` | #318 | |
| `tests/test_project.py::test_iter_workspace_members_none_without_toml` | yes | yes | `project.iter_workspace_members` | #318 | |
| `tests/test_templating.py::test_noob_footer_epic_gap_uses_session_not_next_command` | no | no | `_noob_next.md.j2` | #337 | Footer decision table; not marked essential on this branch |
| `tests/test_global_both_skills.py::test_init_writes_both_stems_to_cursor_global_and_keeps_project` | no | no | `materialize_user_global_both_skills` | #339 | Cursor init fans out to `~/.agents/skills` |
| `tests/test_doc_links.py::test_no_unversioned_readthedocs_page_links` | yes | yes | README, `docs/`, `src/issue_flow/templates/` links | #342 | Fast text scan; stops scaffolded projects getting 404 doc links |
| `tests/test_doc_links.py::test_no_mangled_graphify_domain` | yes | yes | README, `docs/`, `src/issue_flow/templates/` links | #353 | Blocks the `iflow-graphify.net` rename artefact |
| `tests/test_doc_quickstart.py` (module) | no | no | `docs/index.md`, `docs/getting-started.md`, `README.md` quick-start tables | #348 | Docs consistency guard; not essential |
| `tests/test_queueplan.py::test_build_queue_closed_external_dependency_does_not_block` | yes | yes | `queueplan.build_queue` (`closed_external`) | #364 | Epic stage N+1 must not look blocked by closed stage N |
| `tests/test_queueplan.py::test_build_queue_blocking_is_transitive` | yes | yes | `queueplan.build_queue` | #364 | A dependant must never be queued ahead of a blocked dep |
| `tests/test_cli.py::test_agent_queue_closed_dependency_outside_queue_is_satisfied` | no | no | `agent.run_queue` outside-dep state lookup | #364 | CLI wiring for `closed_external` |
| `tests/test_workflow_doc.py::test_command_mode_membership_lists_standard_first` | yes | yes | `modes.command_mode_membership` | #358 | Pure; feeds the Modes column |
| `tests/test_workflow_doc.py` (other tests) | no | no | `docs/issue-workflow.md.j2` structure per editor / novice | #358 | Renders via `run_init`; guards the command-reference layout |
| `tests/test_doc_configuration.py::test_all_settings_table_lists_every_config_key_once` | yes | yes | `docs/configuration.md` vs `config_ops.CONFIG_KEYS` | #359 | Adding a knob without documenting it fails fast |
| `tests/test_templating.py::test_cycle_bakes_onfail_default` | no | no | `iflow_cycle` skill/command bake of `cycle_onfail` | #248 | Config default bake; leave unmarked |
| `tests/test_doc_configuration.py` (other tests) | no | no | `docs/configuration.md` layout | #359 | Starts with Common changes; no bare issue numbers |
| `tests/test_worktree_location.py::test_default_is_sibling` / `test_workspace_folder_keeps_sibling_even_with_worktrees_dir` / `test_existing_worktrees_dir_is_used` | yes | yes | `gitutils.resolve_worktree_location` | #328 | Core location rules; pure, fast |
| `tests/test_worktree_location.py` (other tests) | no | no | fallbacks, `~`, CLI add/remove, project-vs-user override | #328 | Uses real temp git repos |
| `tests/test_self_update.py` (module) | no | no | `self_update.run_self_update`, receipt inspect | #382 | Mocked uv/CLI; leave unmarked |
| `tests/test_templating.py::test_cleanup_bakes_on_bleeding_edge` | no | no | cleanup skill/command bake of `on_bleeding_edge` | #382 | Config default bake |
| `tests/test_doc_configuration.py::test_all_settings_table_lists_every_config_key_once` | yes | yes | `docs/configuration.md` vs `CONFIG_KEYS` | #382 | Already essential; covers new knob |
| `tests/test_agent_sync_branch.py::test_stacked_child_auto_detects_squash_landed_parent` | no | no | `agent._detect_stacked_base`, `gitutils.content_landed`, `rebase_onto(base=)` | #386 | Real git repos; the drive stopper (stacked child on squash-landed parent) |
| `tests/test_agent_sync_branch.py::test_design_guide_and_status_conflicts_resolve_keep_both` | no | no | `agent._resolve_sync_conflicts`, `history.resolve_additive_conflict` | #386 | Registry-table + status-file keep-both |
| `tests/test_history.py::test_additive_resolver_refuses_heading_and_prose` | no | no | `history.resolve_additive_conflict` | #386 | Refusal floor for the widened resolver |
| `tests/test_config.py::test_cycle_nonyolo_default_and_precedence` | no | no | `Settings.resolve_cycle_nonyolo`, `modes.normalize_cycle_nonyolo` | #386 | toml > env > default; invalid ignored |
| `tests/test_cli.py::test_agent_state_reports_version_drift` | no | no | `agent.version_drift_fields`, `rendered_skills_version` | #386 | Stale-skills warning surface |
| `tests/test_version.py::test_version_comes_from_package_metadata` | yes | yes | `issue_flow.__version__` | #386 | Root cause of every stale `issue-flow-version` stamp; cheap |
| `tests/test_cleanup_yes_warning.py` (module) | no | no | `init._warn_cleanup_yes_a2` | #388 | Warning when `cleanup_yes_a2` is on; leave unmarked |
| `tests/test_workspace_cleanup.py` (module) | no | no | `agent.run_workspace_cleanup`, `classify_local_branches`, `--apply` / `--yes-delete-squash-landed` | #392 | Real temp git repos (~12 s); AC1 bucket parity, refusals, non-ff skip, `unique_work` never deleted |
| `tests/test_templating.py::test_cleanup_documents_workspace_mode` | no | no | cleanup skill/command workspace-mode text | #392 | Text contract; leave unmarked |
| `tests/test_templating.py::test_cleanup_bakes_yes_knobs` | no | no | cleanup/close skill bake of `cleanup_yes_*` / `auto_cleanup` | #388 | Config default bake; leave unmarked |
| `tests/test_doc_configuration.py::test_all_settings_table_lists_every_config_key_once` | yes | yes | `docs/configuration.md` vs `CONFIG_KEYS` | #388 | Already essential; digit keys (`cleanup_yes_a1`) must match |
| `tests/test_templating.py::test_issue_create_skills_use_body_file_not_bash_heredoc` | no | no | `_gh_body_file.md.j2` included from issue/fix/close | #380 | Docs/skill contract; leave unmarked |
| `tests/test_graphify_gitignore.py` (module) | no | no | `surfaces.sync_graphify_gitignore`, `note_tracked_graphify` | #400 | Temp git repo for the tracked-path note; leave unmarked |
| `tests/test_templating.py::test_iflow_plan_graphify_gitignored_refreshes_without_auto_flag` | no | no | plan / epic / graphify templates when `graphify_gitignored` | #400 | Text contract; leave unmarked |
| `tests/test_config.py` (`resolve_graphify_gitignored` asserts) | no | no | `Settings.resolve_graphify_gitignored` | #400 | Same knob-precedence tests as other `[issueflow]` flags; leave unmarked |
| `tests/test_doc_configuration.py::test_all_settings_table_lists_every_config_key_once` | yes | yes | `docs/configuration.md` vs `CONFIG_KEYS` | #400 | Already essential; a new knob missing from the table fails here |
| `tests/test_templating.py::test_hands_off_bakes_graphify_and_skips_confirms` | no | no | plan / epic / drive / yolo / cycle / auto templates when `hands_off` | #402 | Text contract; leave unmarked |
| `tests/test_config.py` (`resolve_hands_off` asserts) | no | no | `Settings.resolve_hands_off` | #402 | Project config beats `ISSUEFLOW_HANDS_OFF`; leave unmarked |
| `tests/test_modes.py::test_read_hands_off_missing_key_is_none` | no | no | `modes.read_hands_off`, `write_default_config` | #402 | Missing key is unset; default false when written |
| `tests/test_cli.py::test_mode_hands_off_yes_renders_skip_confirm` | no | no | `issue-flow mode` plus rendered drive skill | #402 | Real `update` into a temp dir; leave unmarked |
| `tests/test_cli.py::test_mode_prints_hands_off` / `test_mode_hands_off_decline_does_not_write` / `test_mode_unknown_target_exits_2` | no | no | `issue-flow mode` print, decline, unknown target | #402 | Leave unmarked |
| `tests/test_doc_configuration.py::test_all_settings_table_lists_every_config_key_once` | yes | yes | `docs/configuration.md` vs `CONFIG_KEYS` | #402 | Already essential; `hands_off` must appear once |

**Columns**

- **Essential?** — currently marked with the configured pytest marker.
- **Always?** — should stay essential even after the originating issue closes.
- **Code under test** — modules/symbols (graphify can help).
- **Issue** — GitHub number that introduced or last reviewed the test.
- **Notes / demote?** — why essential, or candidate for demotion.
| `tests/test_skill_lint.py` parser + per-check tests (`test_parse_*`, `test_*_name*`, `test_description_*`, `test_unknown_key_warns`, …) | yes | yes | `skill_lint.parse_frontmatter` / `lint_skill` | #268 | Pure, tmp-dir only; spec rules for every skill |
| `tests/test_skill_lint.py` guard + doctor tests (`test_every_packaged_skill_is_spec_clean`, `test_side_files_keep_references_one_level_deep`, `test_pick_router_points_at_capture_and_comments`, `test_doctor_*`) | no | no | rendered packaged skills (all editors, pstack all), `agent.audit_skill_spec` | #268 | Scaffolds via `run_init` / invokes the CLI |
| `tests/test_command_surface.py::test_mode_file_prohibitions_do_not_creep_back` | no | no | mode-file templates under `templates/skills/iflow_*/` | #410 | Ratchet: total `do not` / `never` hits ≤ `MODE_PROHIBITION_CAP`; lower the cap after a pass |
| `tests/test_hooks.py` (module) | no | no | `hooks.install` / `uninstall` / `status` / `refresh_installed` / `run_pre_commit` | #101 | Real temp git repos; one test drives `git commit` through the installed hook |
| `tests/test_tracking.py::test_plan_sweep_done_only_skips_unfinished` | no | no | `tracking.plan_sweep(done_only=True)` | #101 | Pure tmp-dir |
| `tests/test_agent_verify.py` (module) | no | no | `verify.*`, `agent.run_verify` | — | Real temp git repos and nested pytest runs; an unmarked failing test must block; evidence goes stale on any later code edit |
| `tests/test_merge_gate_config.py` (module) | no | no | `test_command`, `yolo_max_files`, `yolo_max_lines` settings | — | Pure tmp-dir |
| `tests/test_merge_gate.py` (module) | no | no | `merge_gate.*`, `agent.run_pr_ready(hands_off / yolo)` | — | Real temp git repos, faked PR; red or pending CI must stop a merge without branch protection |
| `tests/test_evals.py` (module) | no | no | `evals/run.py::prepare`, `evals/score.py` | — | Sets up real temp repos with a fake `gh`; runs no model |
| `tests/test_guidance.py` (module) | no | no | `Settings.resolve_guidance`, `cli guidance` / `prep`, `migrate._migrate_guidance`, both renders of the lifecycle skills | — | Word budgets per level; both levels must name the same commands |
| `tests/test_step_profiles.py` (module) | no | no | `step_profiles.*` | #113 | Rewritten for guidance, model, and effort overrides |
| `tests/test_handoff.py` (module) | no | no | `handoff.*`, `agent.run_verify`, `brief` handoff field | — | Real temp git repos and nested pytest runs; the second failed attempt writes the file |
| `tests/test_agent_brief.py` (module) | no | no | `brief.*`, `agent.resolve_payload` / `state_payload` / `preflight_payload` | — | Real temp git repos; every lifecycle skill must include `_start.md.j2` |
