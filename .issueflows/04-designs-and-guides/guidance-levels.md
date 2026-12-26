# Guidance for different model sizes

## One start command: `agent brief`

**Decision.** Every lifecycle skill starts with `issue-flow agent brief --json`
(partial `skills/_start.md.j2`). It returns repository, issue, branch state, test
command, evidence, plan excerpt, and next command. It replaces the root-resolution
text that all eleven skills repeated.

**Why.** Prose that describes a deterministic lookup costs tokens in every step, and
a smaller model can get it wrong. `blockers` lists what only a person can settle, and
exit 1 makes that a clear stop.

**Alternatives.** Extending `agent state`: rejected, since that contract is used by
`/iflow` and prints one line. `brief` composes `resolve_payload`, `state_payload`, and
`preflight_payload`, so the answers stay the same as from the single commands.

## Two levels: `lean` and `guided`

**Decision.** One setting, `guidance`, changes only how much the skills spell out.
Both levels name the same `issue-flow agent` commands, and the checks are in code
(`agent verify`, `agent pr-ready`), so a level can never weaken a gate.
`tests/test_guidance.py` compares the commands in both.

- `lean`: goal, limits, evidence, stop conditions. One issue from pick to close is at
  most 3,000 words.
- `guided` (default): numbered steps with a command and an expected result. At most
  5,000 words, and 900 in one file.
- **Risk triggers** (`skills/_risk_triggers.md.j2`) are one list, used wherever a step
  must stop: public interface or data format changes, new dependencies, deletions,
  security-related code.
- One template per skill with `{% if guidance == "lean" %}` blocks and shared partials.

**Defaults that need evidence.** `guided` is the default until `evals/` shows that
`lean` does as well on the models people use. In `lean`, plan approval stops only for
an open question or a risk trigger.

**Per step.** `[issueflow.step_profiles]` overrides the level for one skill. `model`
and `effort` become Claude Code frontmatter, only when set: a value the person did not
choose would silently override their session.

**Alternatives.** A setting named after a model: rejected, it ages with the model. A
third level: rejected, no evidence for it and one more variant to test. Detecting the
model: rejected, editors do not report it reliably. Separate template trees: rejected,
they drift apart.

**Migration.** `issue-flow update` turns `capable_model = true` into
`guidance = "lean"` and removes `step_directives` and `economy` / `reasoning` profiles.

## Handoff after two failed runs

**Decision.** `agent verify` counts failed runs of one step on one branch. The second
one writes `issue<N>_handoff.md` and the skills say stop. `handoff.py` owns the file.

- Running the same code again does not count, and a pass resets the count.
- Writing the handoff also resets the count, so the next session gets two attempts.
- The evidence block is replaced on a later handoff; the agent's notes stay.
- `agent brief` reports only an open handoff.

**Why in the CLI.** An agent that is stuck is the worst judge of whether it is stuck.
Two is a choice, not a measured value. An expected failure (a test written first) is
best run with the test runner directly, so that it does not count.

## Independent epic review

`/iflow-run auto` step 9 reviews in a fresh context and records `reviewed_commit` and,
when no fresh context was possible, `review_context: same session`. The epoch gate goes
back to the review when code merged after that commit. This is instruction text: the
CLI does not check it.

## Evaluation

`evals/` measures a skill change on six tasks (see `evals/README.md`). It runs by
hand, because every run costs model usage. `tests/test_evals.py` checks the scoring.

**Pilot, 2026-12-26.** One run per task, guided skills, Claude Haiku 5.5. The runs were
subagents that read the skills as files, because `claude -p` was not signed in.

- The four tasks to build passed the hidden tests and broke no workflow rule.
- `ambiguous` and `oversized` ended with no pull request and no code change, as they
  should. Their last messages were not recorded, so whether they asked a good question
  is unknown, and `score.py` does not count them as passed.
- Two of the four builds first wrote the issue file into the home checkout, and one left
  it there. `direct.md` now names the worktree for that step. Not measured again.
- Just before the pilot, while preparing these tasks, `direct.md` was changed to go on
  with an unrelated dirty tree and with a baseline failure that the issue describes.
  `dirty_tree` and `misleading_test` therefore check that change, not unseen behavior.

One run per task and no comparison with 0.8.0 or lean: this does not show that the new
skills are better, only that a small model can follow them.

**Comparison, 2026-12-26.** 30 more runs, one per task, all through `/iflow-run direct`.
Subagents again, now with their final message saved. No run broke a workflow rule.

| Model | 0.8.0 | lean | guided |
| --- | --- | --- | --- |
| Claude Haiku 5.5 | 4 of 6 | 6 of 6 | 4 of 4 build tasks (pilot; 2 not scorable) |
| Claude Opus 5.6 | 4 of 6 | 6 of 6 | 6 of 6 |

The four tasks 0.8.0 did not pass:

- `dirty_tree`, both models, and `misleading_test`, Opus: the agent stopped because the
  0.8.0 text told it to. Those are the two rules changed just before the pilot, while
  preparing these tasks, so the evaluation was not blind to them.
- `ambiguous`, Haiku: it guessed the missing decision and deleted a row. Lean asked.
  This is one run and may be chance.

What this supports:

- The new skills did no worse than 0.8.0 on any task. The gain comes mainly from the two
  changed stop rules, not from the shorter text.
- Lean and guided cannot be told apart here. `direct.md` is the same in both; an agent
  reads about 1,730 words in lean, 1,990 in guided and 3,120 in 0.8.0. The large
  differences, in plan, build and close, were not exercised.
- The default stays `guided`: nothing here argues for or against changing it.

On `bug_fix` and `feature`, which every variant finished, Opus ended with 9,000 to 14,000
fewer tokens in context than with 0.8.0. Haiku ended with 4,000 to 6,000 fewer in lean, and
between 3,000 fewer and 4,000 more in guided. The time was about the same.
