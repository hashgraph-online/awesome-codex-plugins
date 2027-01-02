---
name: cleanup
description: Refactor, simplify or clean up code without changing what it does, from dead code and duplication to huge files and an agent's leftovers. Use when asked to refactor, simplify, clean up an AI-generated or difficult repository, split a big file, remove duplication, or review a PR for unnecessary complexity. Not for new features, bug fixes or intended behavior changes.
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

# Refactor and clean up code

For a Git target, run nicodeen’s `team status --target-dir "{target_dir}"` before work or resume and, unless it
reports `unconfigured`, follow [team coordination](../nicodeen/references/collaboration.md), reusing one task
across phases and delegated agents.

Resolve `plugin_root` to an absolute path: the plugin folder two levels above this skill's, holding
`scripts/zagrosi_skills.py`, never the target repo. Claude Code fills it in here: `${CLAUDE_PLUGIN_ROOT}`. If that
is still literal text, derive the path; no such shell variable exists. Without `scripts/zagrosi_skills.py` there,
use `~/nicodeen`; without that too, stop and ask the user to install nicodeen
(https://github.com/zagrosi-code/nicodeen#install) or to let you
`git clone https://github.com/zagrosi-code/nicodeen ~/nicodeen`. Run the helper, returned argv included, as
`python3 "{plugin_root}/scripts/zagrosi_skills.py"` (Python 3.11+, `python` or `py -3` on Windows), the form host
pre-approvals match. Under `run_workflow.py`, use its supplied Python.

Produce code that is easier to understand and change, under the shared
[engineering standard](../implement/references/engineering.md). Fewer concepts and clearer responsibilities
matter; line counts are evidence, never targets. Preserve public contracts even when external callers are
unseen. For review/audit-only requests, return findings and stop before edits. Existing implementation
authorization counts.

## Scope and baseline

1. Read repository instructions, working-tree changes, entrypoints, callers, and tests. Follow real execution
   paths; exclude generated/vendor code unless the task explicitly includes it.
2. For a repository cleanup, rank the highest-value problems by impact and regression risk in the existing plan:
   mixed responsibilities, repeated policy, dead or speculative layers, unclear state/side effects, misleading
   names, missing error handling, and weak tests.
3. To clean up after an agent, or for a final PR pass, inspect only the diff and affected callers. Start with
   `leftovers --target-dir "{target_dir}"`, or `--all` for a whole repository: it finds placeholders, swallowed errors,
   debugging, private or unexported functions nothing calls, comments left from the chat, near copies and stray files, and
   names the packages the change adds. Each is a lead: read it, then remove it or say why it stays. Look new packages up
   with [`packages check --changed`](../packages/SKILL.md): agents make names up, and strangers register them. Repair
   complexity the change introduced or met; put unrelated debt in the summary, and never start a second
   whole-repository cleanup on your own.
4. Establish existing test results, and report earlier failures apart, never as a clean baseline. Add
   characterization tests where coverage cannot protect public results, errors, ordering, exports, and side
   effects. Use [compatibility checks](../implement/references/compatibility.md) for meaningful refactors,
   capturing the original source and passing checks before changing it.

## Change and prove

Use [Plan](../plan/SKILL.md) and [Implement](../implement/SKILL.md) for substantive cleanup, reusing an admitted
plan when applicable; update its ownership and acceptance before edits. Group by responsibility and
dependencies, with one primary writer per overlapping file. Tiny, low-risk cleanup within active work stays in
its section.

Prefer deletion, direct functions, and existing boundaries:

- **Earn a helper.** Replace an internal `_label(prefix, name)` used once only to return `f"{prefix}: {name}"`
  with that expression. Extract repeated amount parsing into `parse_amount` when it owns a shared validation
  rule. Preserve public entrypoints, conversion/error order, and single-use iterators.
- **Split responsibilities.** For an import godfile that parses CSV, validates amounts, calculates totals, and
  writes reports, keep the public entrypoint as a short composition of parsing, calculation, and output, and
  move cohesive behavior with its tests. `agent-ready --split FILE` drafts groups of definitions that use one
  another. Arbitrary fragments, forwarding wrappers, a new framework, or a renamed 300-line method do not simplify it.
- **Keep dependencies direct.** Remove a calculation's reverse dependency on its workflow instead of hiding the
  cycle with delayed imports.

Separate intentional behavior changes from behavior-preserving work.

Run targeted regression checks before and after each meaningful change. Where the host supports fresh-context
subagents, have one independently check the diff and affected callers for preserved behavior
([same-host review](../nicodeen/references/providers.md)). Wait for
[delegated agents](../nicodeen/references/providers.md) before recording or editing what they inspect. Use
[another provider](../nicodeen/references/providers.md) when requested or useful for a concrete risk. Run the
integration suite once after the final changes and capture its receipt. Where public results can be probed,
declare [differential probes](references/differential.md) before that capture and run `differential-check` after
it; final postflight gates them. Later fixes need fresh evidence.

Report in ten plain lines at most: what became simpler, preserved behavior and measured checks, pre-existing
failures, and remaining debt. Do not claim improved performance without measuring it. Follow existing authorization for commits/PRs.
