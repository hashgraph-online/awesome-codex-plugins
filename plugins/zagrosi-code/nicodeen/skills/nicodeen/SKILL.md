---
name: nicodeen
description: Take a software request through the appropriate nicodeen workflow, from a brief or existing plan to verified code. Use when asked to build a feature, fix a bug, change code across files, or resume a nicodeen workflow. Not for typo fixes, one-line edits or questions about code.
allowed-tools:
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" team status *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" status *)
  - Bash(py -3 "${CLAUDE_PLUGIN_ROOT}/scripts/zagrosi_skills.py" next-section *)
---

# nicodeen

For help or standalone review, route straight to the matching read-only skill below.
For a Git target, run nicodeen’s `team status --target-dir "{target_dir}"` before
work or resume and, unless it reports `unconfigured`, follow [team coordination](references/collaboration.md),
reusing one task across phases and delegated agents.

Resolve absolute `plugin_root`: the plugin directory two levels above this skill's
folder, containing `scripts/zagrosi_skills.py`; never the target repo. Claude Code
substitutes it when loading this skill: `${CLAUDE_PLUGIN_ROOT}`. Literal text there
means the file was read directly: derive the path; no such shell variable exists.
Without `scripts/zagrosi_skills.py` there, stop; ask the user to install nicodeen:
https://github.com/zagrosi-code/nicodeen#install.
Prefix helper calls and returned argv with `python3 "{plugin_root}/scripts/zagrosi_skills.py"`
(Python 3.11+, `python` or `py -3` on Windows) for host pre-approvals.
Under `run_workflow.py`, use its supplied Python.
Install optional [project hooks](references/hooks.md) only when the user asks.

Choose the shortest route that completes the user's request. Inspect repository
instructions, the working tree, relevant callers/tests, and any existing nicodeen
artifacts before creating new ones. Preserve unrelated work.

## Route once

| Starting point | Load |
|---|---|
| Help, examples or a question about available workflows | [Help](../help/SKILL.md), without starting work |
| Review an existing PR or diff without changes | [Review](../review/SKILL.md) |
| Several independent products or planning units | [Project](../project/SKILL.md), then each ready unit; resume from its ledger, below |
| Bug, failing test, crash or regression whose cause is unknown, or an unresolved `debug` case in `status` | [Debug](../debug/SKILL.md); it fixes through Plan and Implement, tied to a `REQ-*` |
| Feature, bug with a known cause, or coherent change without an admitted plan | At `lean`, the [lean route](references/lean-route.md) first; [Plan](../plan/SKILL.md), then Implement |
| Unfinished or unadmitted plan | [Plan](../plan/SKILL.md); finish its existing contract |
| Admitted plan or interrupted implementation | [Implement](../implement/SKILL.md); resume persisted progress |
| Small change the user routes to Direct, or a Direct `status.json` | [Direct](../implement/references/direct.md); convert in place if it outgrows Direct |
| Simplify a repository or remove accumulated bad code, with no new feature, bug fix or intended behavior change | [Cleanup](../cleanup/SKILL.md) |
| Test a running project or a change as its users would | [User test](../usertest/SKILL.md) |

Load a phase by invoking its skill, such as `nicodeen:plan`, where the
host supports skill invocation; otherwise read and follow its `SKILL.md`.

Resume a project with `status --path "{project_dir}"`, the folder holding its
`project-manifest.md`. Its ledger gives each `REQ-*` its unit, state and evidence;
follow the `next_action` each call returns, which takes failing and stale evidence
first. `project-reverify` first lists a unit's recorded checks: approve only test
commands the unit's plan or journeys name, asking the user about any other, by
running its `next_command` with a host timeout above `--timeout` times its checks,
or in the background. Debug a failing rerun in that unit's folder.

For a small change, keep one compact section; do not split it into a project.
Use `lean` unless the user requests `standard`/`deep` or material risk warrants
more investigation. Explain a depth change briefly. Every depth preserves the
same behavior, ownership, and verification obligations. [State-first](../implement/references/state-first.md)
lean is opt-in: use it only when the user asks or a state-first `status.json` exists.
[Direct](../implement/references/direct.md) is opt-in too. When a change
meets all its criteria (a Git work tree; about 100 changed lines or fewer, no binary
files; none of its risk triggers, such as a public contract, schema, migration, auth
or payments; one owner), say so in one line, naming each, and keep the default route
unless the user opts in.

An implementation request authorizes moving through planning and implementation;
continue without asking again at each phase. A plan, audit, or review-only request
stops at that deliverable. Ask only about unresolved decisions that materially
affect the result. Existing user authorization governs commits and publication.

## Quality and review

Apply the shared [engineering standard](../implement/references/engineering.md)
throughout. Repair encountered bad code within the task's execution path, with
before/after behavioral checks. Before delivery, review the changed code and
relevant callers once for unnecessary complexity and regressions. Record broader
debt separately instead of expanding a completed PR indefinitely.

When the user requests multiple providers/models, or another provider's perspective
addresses a concrete risk, use [provider reviews](references/providers.md).
Keep one primary writer and consolidate findings into the existing review.
Never substitute another provider/model silently or treat reviewer agreement as
proof that tests pass. Run delegated agents on the
[model tier](references/providers.md) their role sets.
Use `route-model` before delegating when preferences, risk or model availability affect the choice.
Report the selected and observed models separately. See [routing examples](../../docs/routing.md).

For a PR that delivers part of a larger plan, use [section groups](../../docs/section-groups.md)
to reserve and verify its sections. For stacked PRs or environment handoffs, use
[delivery status](../../docs/delivery.md) to identify changed parents and cite each
outcome. When reporting effort, use [build measurements](../../docs/build-measurements.md)
and identify any missing observations. To bind a finished compact plan's evidence
to its PR, use [attestations](../../docs/attestations.md).

Finish with the result, actual verification, remaining limitations, and the saved
artifact location. Name runnable user-facing changes no user test exercised.
Distinguish code completion, PR/CI state, and deployment.
