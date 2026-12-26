---
title: Fast-track a small issue
---

# Fast-track a small issue

## Goal

Ship a **small, low-risk** change (docs tweak, tiny fix) under one confirm:
`capture → plan → build → close`, then auto-merge.

## Steps

**Option A — label**

1. Put the configured `yolo` label on the GitHub issue (default name: `yolo`).
2. Run `iflow pick`, confirm the issue. Pick folds the yolo chain into that
   confirm — no second prompt.

**Option B — explicit**

1. Already on an issue branch with a clean tree and green tests.
2. Run `iflow run yolo <N>` (or `/iflow-run yolo`). Confirm once.
3. Chain runs through close: changelog without a prompt, PR squash-merged
   once `issue-flow agent pr-ready --yolo` passes: the tests passed on exactly
   that code, no check is failing or pending, and the change is within
   `yolo_max_files` / `yolo_max_lines` (default 10 files / 400 lines). Otherwise
   the PR stays open for you. A repository without CI is reported as such.

Use yolo only when scope is clearly small. Ambiguity, failed tests, or a dirty
unrelated tree **stops** the chain — fall back to the linear commands.

## Related

- [Label-driven flows](../configuration.md#label-driven-flows) — `label_flows` / `yolo_label`
- [Command reference](../issue-workflow.md) — `/iflow-run yolo` section
- [Work one issue end-to-end](work-one-issue.md) — non-hands-off path
- [Run a cycle of issues](cycle.md) — batch many yolo-fit issues
