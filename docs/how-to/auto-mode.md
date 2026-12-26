---
title: Use auto mode
---

# Use auto mode

## Goal

Run an **unattended** path over a **confirmed epic**: cycle one published
stage's issues, then adversarial review between epochs, honouring a loop
budget. Auto does **not** create epics — draft, confirm, and publish first
([Create and run epics](epics.md)).

## Steps

1. Prerequisites: epic plan `Status: confirmed`, published stage with open
   children, clean default branch, green project tests.
2. Run `iflow run auto <N>` (or `/iflow-run auto <N>`). Confirm once up front
   (overnight contract).
3. Orchestrator selects the earliest unfinished published stage, drives it via
   `/iflow-run cycle`, records `auto_status.md`, then runs adversarial review
   (`review` token).
4. On findings: re-queue within the loop budget (default **2**, override
   `loops:<n>` or `[issueflow].auto_adversarial_loops`), or **stop and ask**
   (accept / grant more loops / abort).
5. Advance to stage `k+1` only when stage `k` is clear. Otherwise the run ends
   `epoch_gated`.
6. `/iflow-cleanup` stays out-of-band — run it yourself after merges.

Stop conditions (failed tests, refused merge, ambiguous scope) abort the whole
auto run and leave you on the default branch when possible.

## Example

```text
iflow issue epic 42                  # draft + confirm plan
iflow issue epic 42 publish stage 1  # children must exist on GitHub
iflow run auto 42 dry-run          # show stage + queue (no confirm)
iflow run auto 42                  # overnight confirm → cycle + review
iflow run auto 42 stage 2          # optional: pin a stage
iflow run auto 42 loops:3          # optional: raise adversarial budget
iflow run auto 42 review           # adversarial pass only
iflow run auto 42 status           # print auto_status.md / epic-status
```

Auto vs cycle: `iflow run cycle epic 42 stage 1` batch-yolos one stage with no
review loop. `iflow run auto 42` adds adversarial review and the next-stage gate.

## How the review stays independent

The review runs in a fresh context: a subagent, or a new session. It gets the issue
specs, the goals, the diff, and the test result, not the history of the work. It
records the commit it read as `reviewed_commit` in `auto_status.md`. When more PRs of
the stage merge after that commit, the review runs again before the next stage. When a
fresh context is not possible, the file says `review_context: same session`.

## Related

- [Create and run epics](epics.md) — plan + publish first
- [Run a cycle of issues](cycle.md) — batch yolo without the review loop
- [Configuration](../configuration.md) — `auto_adversarial_loops`
- [Command reference](../issue-workflow.md) — `/iflow-run auto`
- Design notes: [hands off runs notes](https://github.com/jepegit/issue-flow/blob/main/.issueflows/04-designs-and-guides/hands-off-runs.md#advanced-auto-mode)
  (issue-flow repository)
