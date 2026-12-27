# Development Skills

**Development Skills helps you ship reliable code with less back-and-forth.**

It gives Claude Code, Codex and Antigravity a shared workflow for challenging assumptions, catching regressions and reviewing code independently.
For planned changes, you agree on acceptance criteria before coding starts.
A second agent then reviews the diff against those criteria without seeing the author's conversation.

[Install](#install) · [Development loop](#the-development-loop) · [Featured skills](#featured-skills) · [All skills](docs/GUIDE.md#skills) · [Settings](#adjust-the-workflow)

## The development loop

The [development loop](shared/development-loop.md) selects skills based on the change.
A small, clearly defined local fix goes straight to implementation and tests. Planned work follows the full loop.

<p align="center">
  <picture>
    <source media="(max-width: 760px)" srcset="docs/images/development-loop-mobile.svg">
    <img src="docs/images/development-loop.svg" alt="Design and approve the plan, then build and test. Independent review sends serious issues back for fixes and retesting. Explain the result and update the docs.">
  </picture>
</p>

**Design.** [brainstorming](skills/brainstorming/SKILL.md) checks the code and project rules before asking you questions.
[rethink](skills/rethink/SKILL.md) challenges the first solution, even the agent's own. Can an existing library replace that new dependency?

**Approval.** Changes to stored data, authentication or shared contracts need a plan, as do migrations and deployments.
So do unresolved decisions that affect others or cannot be undone.
You can approve, edit or cancel the plan. The agent [records the work and the reasons behind it](docs/GUIDE.md#follow-a-change).

**Verification.** [create-test](skills/create-test/SKILL.md) defines what would prove the change works.
For a bug, the same test must fail before the fix and pass afterward.
For a large refactor, the agent compares both versions on identical inputs, including side effects and errors.

**Independent review.** [staff-review](skills/staff-review/SKILL.md) gives a fresh agent the request, diff and test results without the author's conversation.
The reviewer sketches its own solution before reading the diff. Your agent fixes serious findings and reruns the checks.

**What you get.** [explain-diff](skills/explain-diff/SKILL.md) walks you through the new behavior, failure cases and trade-offs.
[align-docs](skills/align-docs/SKILL.md) updates the affected guides and checks their links.

## Featured skills

You can also call a skill by name. For example, use `$rethink` in Codex, `/development-skills:rethink` in Claude Code or `/rethink` in Antigravity.

### Get a second opinion

[expert](skills/expert/SKILL.md) asks a fresh agent to weigh a difficult technical choice against your constraints and measurements.
[phone-a-friend](skills/phone-a-friend/SKILL.md) brings in a different model family to challenge a plan or review a diff.
You see where the reviewers disagree and what evidence would settle it.

### Delegate a larger change

[refactor-loop](skills/refactor-loop/SKILL.md) improves the code while preserving observable behavior.
[evolve-loop](skills/evolve-loop/SKILL.md) can change behavior toward an agreed goal and records each intended difference.
Both work on a separate branch, verify each change and can commit locally.
You control the push and merge. [How to start a loop](docs/GUIDE.md#run-a-longer-task).

### Protect your data

[data-modeling](skills/data-modeling/SKILL.md) turns business rules into database constraints and tests.
It checks that invalid records fail, existing records survive a migration and repeated imports leave unchanged rows alone.

### Compare coding agents on your codebase

[ai-agent-bench](skills/ai-agent-bench/SKILL.md) gives each agent the same task, starting commit and acceptance checks in an isolated worktree.
Compare the resulting diffs, test results, elapsed time, token use and cost where available.

[Browse all skills](docs/GUIDE.md#skills) · [Evaluate the plugin](evals/README.md)

## Install

### Claude Code

Run these commands in Claude Code.

```text
/plugin marketplace add reidemeister94/development-skills
/plugin install development-skills@development-skills
```

### Codex

Run this command in a terminal.

```sh
codex plugin marketplace add reidemeister94/development-skills
```

Open `/plugins` in Codex and install `development-skills`. Review the hooks before trusting them.

### Antigravity

From a checkout of this repository, run the installer with [uv](https://docs.astral.sh/uv/) and `agy` available.

```sh
uv run scripts/build_antigravity.py
```

The installer builds a separate copy, adapts the reviewer and hooks, validates it and calls `agy plugin install`.
To inspect the files first, use `--build <output-directory>` with an unused destination outside the repository.

### Check the installation

Start a new session. Ask for the current harness setting using the command for your client.
The reply should identify the active setting and the file that supplied it, or say it used the default.

| Client | Check the setting | Review a branch |
|---|---|---|
| Claude Code | `/development-skills:harness status` | `/development-skills:staff-review` |
| Codex | `$harness status` | `$staff-review` |
| Antigravity | `/harness status` | `/staff-review` |

## Adjust the workflow

The harness controls automatic brainstorming, plan approval, independent review and documentation updates.
It starts **on**. Turn it off to run those steps only when you request them.

To change your default, replace `status` with `off` or `on`.
Add `--project` to change only the current repository. For example, in Codex use `$harness off --project`.
Start a new session after changing the setting.

| File | Applies to |
|---|---|
| `.agents/development-skills.conf` at the Git root | This project. Commit the file to share the setting. |
| `~/.agents/development-skills.conf` | Your other projects. |

Each file holds one line, `harness=on` or `harness=off`. The project file wins. Invalid settings select `on`.
Project permissions, data integrity checks and verification still apply.

## Hooks

Hooks are scripts that run at specific points in a session. Review [the scripts](hooks/) before enabling them.

| When | What the plugin does |
|---|---|
| Session starts | Loads the [workflow](shared/development-loop.md) and [writing rules](shared/writing.md). Claude Code loads writing rules as an output style. |
| A subagent starts | Supplies design principles and naming rules unless the subagent inherits them. |
| You send a prompt | Reminds the agent which language and workflow to use. |
| A tool tries to change a table | Requests [data modeling](skills/data-modeling/SKILL.md) before recognized schema writes. This reminder has a retry limit. |
| A tool edits a file | Runs a configured, available [formatter](.agents/rules/formatting-hooks.md). |
| You approve a Claude Code plan | Continues the approved work. |
| A task ends | Reminds the agent to check affected docs after background work finishes. |

If hooks are unavailable, follow the [manual steps](docs/GUIDE.md#work-without-hooks).
See the [Codex](skills/using-development-skills/references/codex-tools.md) and [Antigravity](skills/using-development-skills/references/antigravity-tools.md) tool maps for client differences.

## Contribute

Read [CONTRIBUTING.md](CONTRIBUTING.md) to set up a local checkout and run the checks without paid model sessions.
See the [changelog](CHANGELOG.md) for release notes.

Inspired by Jesse Vincent's [superpowers](https://github.com/obra/superpowers). Distributed under the [MIT license](LICENSE).
