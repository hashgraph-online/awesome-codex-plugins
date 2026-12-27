---
name: nicodeen
description: Build a feature or fix a bug end to end, with a plan, tests first, code review and saved progress. Use when asked to build a feature, fix a bug, change code across files, resume or hand over work, or when the user names nicodeen. Not for typo fixes, one-line edits or questions about code.
license: MIT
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

# Plan, build, test and review a change

“Use nicodeen to …” means this skill: pick a route.

For a Git target, run nicodeen’s `team status --target-dir "{target_dir}"` before work or resume and, unless it
reports `unconfigured`, follow [team coordination](references/collaboration.md), reusing one task across phases
and delegated agents.

Resolve `plugin_root` to an absolute path: the plugin folder two levels above this skill's, holding
`scripts/zagrosi_skills.py`, never the target repo. Claude Code fills it in here: `${CLAUDE_PLUGIN_ROOT}`. If that
is still literal text, derive the path; no such shell variable exists. Without `scripts/zagrosi_skills.py` there,
use `~/nicodeen`; without that too, stop and ask the user to install nicodeen
(https://github.com/zagrosi-code/nicodeen#install) or to let you
`git clone https://github.com/zagrosi-code/nicodeen ~/nicodeen`. Run the helper, returned argv included, as
`python3 "{plugin_root}/scripts/zagrosi_skills.py"` (Python 3.11+, `python` or `py -3` on Windows), the form host
pre-approvals match. Under `run_workflow.py`, use its supplied Python.

Choose the shortest route that completes the request. Read the repository's instructions, working tree,
callers/tests and nicodeen artifacts first. Preserve unrelated work.

## Route once

| Starting point | Load |
|---|---|
| What nicodeen can do | [Help](../help/SKILL.md) |
| Review an existing PR or diff without changes | [Review](../review/SKILL.md) |
| Several products or planning units | [Project](../project/SKILL.md), then each ready unit; resume from its ledger |
| Bug, failing test or crash of unknown cause, or an unresolved `debug` case in `status` | [Debug](../debug/SKILL.md); it fixes through Plan and Implement, tied to a `REQ-*` |
| Feature, bug with a known cause, or coherent change without an admitted plan | At `lean`, the [lean route](references/lean-route.md) first; [Plan](../plan/SKILL.md), then Implement |
| Unfinished or unadmitted plan | [Plan](../plan/SKILL.md); finish its existing contract |
| Admitted plan or interrupted implementation, also with [several agents](../implement/references/parallel.md) | [Implement](../implement/SKILL.md) |
| Small change the user routes to Direct, or a Direct `status.json` | [Direct](../implement/references/direct.md); convert in place when outgrown |
| Design or critique a page, screen or design system | [Design](../design/SKILL.md); several screens go through Plan |
| Simplify code or remove leftovers, with no new feature, bug fix or intended behavior change | [Cleanup](../cleanup/SKILL.md) |
| Make a codebase easy for agents | [Agent-ready](../agent-ready/SKILL.md) |
| Write tests, find gaps | [Write tests](../write-tests/SKILL.md) |
| Try a project as its users would | [User test](../user-testing/SKILL.md) |
| Undo changes, find lost files | [Undo](../undo/SKILL.md) |
| Build unattended, say where a project stands, take an answer | [Overnight](references/overnight.md) |
| Leave or read a session note | [Handover](references/handover.md) |
| Block risky commands, require passing tests, keep plans through compaction | [Guardrails](../guardrails/SKILL.md) |
| Build, fix, sort or file GitHub issues (`#42`, a link) | [Issues](../issues/SKILL.md) |
| Ready or split a PR, settle conflicts, answer reviews, fix CI | [Pull request](../pull-request/SKILL.md) |
| Check an app's security | [Security check](../security-check/SKILL.md) |
| Check or upgrade packages | [Packages](../packages/SKILL.md) |
| Explain code or changes | [Explain code](../explain-code/SKILL.md) |
| Fix `AGENTS.md`, `CLAUDE.md` or docs, or keep a rule | [Agent instructions](../agents-md/SKILL.md) |

Load a phase as a skill (`nicodeen:plan`), else follow its `SKILL.md`.

Resume a project with `status --path "{project_dir}" --pretty`, the folder of its `project-manifest.md`; follow the
`next_action` each call returns, which takes failing and stale evidence first, after any changed requirement.
`project-reverify` first lists a unit's recorded checks: approve only test commands the unit's plan or journeys
name, asking the user about any other, by running its `next_command` with a host timeout above `--timeout` times its
checks, or in the background. Debug a failing rerun in that unit's folder.

Use `lean` unless the user requests `standard`/`deep` or risk warrants it, and explain a depth change. Every depth
keeps the same obligations.
[State-first](../implement/references/state-first.md) lean is opt-in: only when the user asks or a
state-first `status.json` exists. [Direct](../implement/references/direct.md) is opt-in too. When a change meets
all its criteria (a Git work tree; about 100 changed lines or fewer, no binary files; none of its risk triggers,
such as a public contract, schema, migration, auth or payments; one owner), say so in one line, naming each, and
keep the default route unless the user opts in.

A request to build covers planning and implementation; don't ask again at each phase. A
plan, audit, or review-only request stops there. Ask only about decisions that
change the result. The user's authorization governs commits and publishing.

## Quality and review

Apply the [engineering standard](../implement/references/engineering.md). Repair bad code on
the task's path, with before/after checks. Before delivery, review the changed code and
callers once for regressions and needless complexity; record other debt separately.

For several providers/models, or a concrete risk, use [provider reviews](references/providers.md) with one primary writer. Never silently substitute a provider/model
or treat agreement as proof. Run delegated agents on the
[model tier](references/providers.md) their role sets. Use `route-model` before delegating when preferences,
risk or availability matter ([examples](../../docs/routing.md)); report selected and observed models.

| Need | Use |
|---|---|
| A PR for part of a plan | [Section groups](../../docs/section-groups.md) |
| Stacked PRs or environment handoffs | [Delivery status](../../docs/delivery.md) |
| Reporting effort | [Build measurements](../../docs/build-measurements.md) |
| Binding a plan's evidence to its PR | [Attestations](../../docs/attestations.md) |

Finish in ten plain lines at most: the result, what was checked, what needs the user, where it is saved. Name
runnable user-facing changes no user test exercised. Tell code completion, PR/CI state and deployment apart.
