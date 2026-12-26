---
title: Park and resume
---

# Park and resume

## Goal

Stop mid-issue without abandoning tracking files, then pick the work up later.

## Steps

### Park

1. On the issue branch, run `iflow pause` (or `/iflow-pause`).
2. Agent updates `issue<N>_status.md`, moves the issue group to
   `.issueflows/02-partly-solved-issues/`, and may offer a WIP commit.
3. Home checkout can return to the default branch; leave the issue branch as-is
   until you resume.

### Resume

1. Run `iflow pick`. Parked groups are listed **first**.
2. Confirm the parked issue; capture/branch setup continues from there.
3. Type `iflow` to jump to the next linear step (usually plan or build).

Keep the status checkbox accurate (`- [ ] Done` while unfinished) so sweeps
route the group correctly.

## When the agent gets stuck

After two failed test runs of the same step, `issue-flow agent verify` writes
`issue<N>_handoff.md` next to the plan. It holds the failing command, the end of its
output, the branch, and the commit. The agent adds what it tried and stops, because
more attempts in the same conversation mostly repeat the same mistake.

Start a new session, a stronger model if you have one, and run `iflow build`. Its first
command names the handoff file, so the new session needs nothing from the old one.
When the tests pass, the file is marked as resolved.

## Related

- [Command reference](../issue-workflow.md) — `/iflow-pause`
- [Work one issue end-to-end](work-one-issue.md)
