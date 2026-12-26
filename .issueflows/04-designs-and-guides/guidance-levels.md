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

## Evaluation

`evals/` measures a skill change on six tasks (see `evals/README.md`). It runs by
hand, because every run costs model usage. `tests/test_evals.py` checks the scoring.
