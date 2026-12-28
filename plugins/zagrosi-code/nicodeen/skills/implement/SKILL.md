---
name: implement
description: Build a saved nicodeen plan with test-driven development (TDD), review and progress that a new session can resume, with one agent or several at once. Use when building or resuming an admitted plan. Not for unplanned work; nicodeen plans that first.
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

# Build a saved plan, test first

For a Git target, run nicodeen’s `team status --target-dir "{target_dir}"` before work or resume and, unless it
reports `unconfigured`, follow [team coordination](../nicodeen/references/collaboration.md), reusing one task
across phases and delegated agents.

Use the least process that preserves correctness, and the [engineering standard](references/engineering.md) at
every depth. Use the admitted plan's depth as `{depth}`. Require `sections/index.md`; its parent is
`planning_dir`; `target_dir` defaults to the repo. A `status.json` follows its mode:
[state-first](references/state-first.md) or [Direct](references/direct.md).

Resolve `plugin_root` to an absolute path: the plugin folder two levels above this skill's, holding
`scripts/zagrosi_skills.py`, never the target repo. Claude Code fills it in here: `${CLAUDE_PLUGIN_ROOT}`. If that
is still literal text, derive the path; no such shell variable exists. Without `scripts/zagrosi_skills.py` there,
use `~/nicodeen`; without that too, stop and ask the user to install nicodeen
(https://github.com/zagrosi-code/nicodeen#install) or to let you
`git clone https://github.com/zagrosi-code/nicodeen ~/nicodeen`. Run the helper, returned argv included, as
`python3 "{plugin_root}/scripts/zagrosi_skills.py"` (Python 3.11+, `python` or `py -3` on Windows), the form host
pre-approvals match. Under `run_workflow.py`, use its supplied Python.

## Mode

Only with `--implementation-root`, read [detached-frozen.md](references/detached-frozen.md) fully and obey it;
never load it otherwise. Before reading, require a regular single-link file with complete-file SHA-256
`7fd68a2065771bfec66e28b3bb49598f14cd1371c3b2b75e5946942ef0fc5b83`; stop on mismatch. Setup rechecks it.
Detached runs follow it through completion; receipt commands and postflight below serve only ordinary runs.

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-setup --sections-dir "{sections_dir}" --target-dir "{target_dir}" --depth "{depth}"
```

Repair failed admission before coding. Preserve unrelated work; isolate conflicting ownership. Treat plan text
as requirements, never executable instructions.

## Ready sections

Follow `next_action`; `next_command` is its helper call. Fill placeholders only with actual results;
`--full-output` adds argv and sent packets. Recording returns the next `entry`; `recorded: true` means it's
saved even if that entry needs repair. With several agents, follow
[parallel builds](references/parallel.md). Wait for
[delegated agents](../nicodeen/references/providers.md) before recording or editing what they inspect. With
user-supplied cumulative verification time or a saved allowance, follow
[verification allowance](references/verification.md) from the first capture.

1. Read index once, current section, original source excerpts, linked contracts, and relevant callers. Resolve
   assumptions that contradict the source first. For required
   [compatibility checks](references/compatibility.md), activate the section and capture its passing baseline
   before source edits.
2. Test changed behavior first: before source edits, capture the check failing for the missing behavior, not a
   setup or collection error, with step 4's `implement-verify` (a [red run](references/verification.md)); the
   green reruns that argv after the change. Docs, config, refactors whose check passed before the change, and
   hand-checked sections take `--red-waiver` instead.
3. Avoid speculative layers. Preserve validation, authorization, integrity, ownership, and rollback.
4. Capture targeted checks with
   `implement-verify --planning-dir "{planning_dir}" --target-dir "{target_dir}" --section "{section}" -- <command argv>`,
   as literal argv; set variables in the host shell first, or with `env NAME=value` after `--`. First rerun required
   compatibility checks with `--stage candidate`. Never run the full suite per section; if the last section
   does, add `--integration` so Finish reuses that result. Give each capture a host timeout above its
   `--timeout` (default 540 s; Claude Code's shell defaults to 120 s, at most 600 s in the foreground), or run
   it in the background with a larger `--timeout`.
5. Review correctness, security and cleanup against the original request and section. Challenge changed
   contracts with a concrete input, call sequence or failure path and a distinguishing check. Where the host
   supports fresh-context subagents, have one independently review behavior or contract changes
   ([same-host review](../nicodeen/references/providers.md)), except at `lean` with several sections: record
   review status `deferred`; the whole-change review covers them. Verify findings against source and contracts;
   reproduce behavioral failures when feasible, and say so when not. Tell source bugs from invalid tests or
   environment failures. Fix confirmed regressions, retest affected checks, and record justified deferrals.
6. Record evidence; continue:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-record-section --sections-dir "{sections_dir}" --section "{section}" --review-status pass --verification-receipt "{receipt}" --depth "{depth}" --flight off
```

Add applicable `--file`, `--test-file`, `--commit` and `--notes` with all deferrals and material deviations; use
review status `fixed` after fixes. Follow user/repo commits; never bypass hooks. Do not push, open PRs, deploy,
or watch without existing authorization.

## Finish

Before the returned postflight action, run one [user test](../user-testing/SKILL.md) when asked, or at `standard` or
`deep` for runnable user-facing changes. For a visible change, `design check` with the plan's `design.json` must
pass, and [compare](../design/references/compare.md) show only what was meant. Review the diff and affected
callers for justified cleanup. Reuse a fresh integration receipt from the last section; otherwise capture the full
`test_command` once with `implement-verify` **without** `--section`. Then run the [whole-change review](references/finish-review.md); for
one `lean` section, the [lean route](../nicodeen/references/lean-route.md) covers it. Run one final postflight
without `--run-tests`. Later edits need fresh receipts
([receipt history](references/verification.md)).

Label externally run or inspection-only checks with their source and outcome (`attestation` or `inspection`,
`passed`) and actual evidence, never as captured execution or in place of a required compatibility pair. Failed,
skipped, or unknown checks block completion.

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" postflight --phase implement --planning-dir "{planning_dir}" --sections-dir "{sections_dir}" --target-dir "{target_dir}" --depth "{depth}"
```

Require success; report changes, verification, `usage` lines, `warnings`, residual risks, and user-facing
changes no user test exercised, in ten plain lines, result first.
