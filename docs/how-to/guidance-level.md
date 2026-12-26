---
title: Choose a guidance level
---

# Choose a guidance level

## Goal

Match the skills to the model you use. The **guidance level** changes how much the
skills spell out. Commands, files, test checks, and merge rules are the same in both.

| Level | For | What the agent reads |
| --- | --- | --- |
| `guided` (default) | Smaller and local models, such as Claude Haiku 5.5. Also a safe choice when several models share a repository. | Short numbered steps. Each names a command and the result to expect. |
| `lean` | Frontier models, such as Claude Opus 5.6 and Claude Fable 5.2. | The goal, the limits, the evidence to show, and when to stop. |

Two things behave differently:

- **Plan approval.** `guided` always stops for your approval, except in a hands-off
  run you confirmed. `lean` stops only when the plan has an open question or a risky
  change: a public interface or data format change, a new dependency, a deletion, or
  security-related code.
- **Missing CLI.** `guided` stops and shows the install command. `lean` says so in
  one line and continues with `git` and `gh`.

Which level works better for a given model is not settled by measurement yet. The
[evaluation set](https://github.com/jepegit/issue-flow/tree/main/evals) lets you
compare them on your model.

## Steps

1. From the project root:

   ```bash
   issue-flow guidance          # print the level
   issue-flow guidance lean     # switch, and re-render the skills
   issue-flow guidance guided
   ```

2. To give one step another level, add it to `.issueflows/config.toml` and run
   `issue-flow update`:

   ```toml
   [issueflow.step_profiles]
   iflow_close = "lean"
   ```

3. In **Claude Code**, a step can also choose its model and effort. They become
   `model` and `effort` in the skill's frontmatter. Other editors have no such
   setting, so nothing is written for them.

   ```toml
   [issueflow.step_profiles]
   iflow_build = { guidance = "guided", model = "opus", effort = "high" }
   ```

   `effort` is `low`, `medium`, `high`, `xhigh`, or `max`. Leave both out to keep
   what you chose in the session.

## Coming from `prep fable`

`issue-flow prep fable` still works. It is `guidance lean` plus
`caveman_default = false`, and `prep off` is `guidance guided`. `issue-flow update`
replaces `capable_model` in your config with `guidance`, and removes
`step_directives` and the `economy` / `reasoning` step profiles, which only added
advice that a model could not act on.

## Related

- [CLI: `issue-flow guidance`](../cli.md#issue-flow-guidance)
- [Configuration: `guidance`](../configuration.md#all-settings)
- [Choose a mode](choose-a-mode.md): which commands are installed
