---
name: guardrails
description: Stop an agent from deleting files, wiping databases, reading secrets, force-pushing or finishing while tests fail, and save undo points, with project hooks for Claude Code and Codex. Use when asked to block dangerous commands, protect files, secrets or a branch, require passing tests before the agent stops, or set up safety hooks. Not for a one-time check or a code review.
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

# Guardrails for coding agents

Written rules get skipped; hooks run every time. Turn what the user worries about into the hooks that answer it,
show the change, install it on their yes, and prove that it works.

For a Git target, run nicodeen’s `team status --target-dir "{target_dir}"` before changing files and, unless it
reports `unconfigured`, follow [team coordination](../nicodeen/references/collaboration.md).

Resolve `plugin_root` to an absolute path: the plugin folder two levels above this skill's, holding
`scripts/zagrosi_skills.py`, never the target repo. Claude Code fills it in here: `${CLAUDE_PLUGIN_ROOT}`. If that
is still literal text, derive the path; no such shell variable exists. Without `scripts/zagrosi_skills.py` there,
use `~/nicodeen`; without that too, stop and ask the user to install nicodeen
(https://github.com/zagrosi-code/nicodeen#install) or to let you
`git clone https://github.com/zagrosi-code/nicodeen ~/nicodeen`. Run the helper, returned argv included, as
`python3 "{plugin_root}/scripts/zagrosi_skills.py"` (Python 3.11+, `python` or `py -3` on Windows), the form host
pre-approvals match. Under `run_workflow.py`, use its supplied Python.

## Choose the hooks

| The user wants | Option |
|---|---|
| No deletes outside the project or of worktrees with unsaved work, no reading `.env` files and keys, no push to another remote, no force push to the main branch, no screenshots or large binaries in commits, no wiping of remote databases or cloud resources | `--guardrails` |
| Tests pass before the agent says it is done | `--check "npm test"`, with this project's own command |
| Every turn can be taken back | `--undo` |
| The rules for a file appear when it is read | `--rule-briefs`, once the project has [rules](../../docs/rules.md) |
| A long nicodeen build keeps its place after compaction | `--planning-dir "{planning_dir}"`, and `--stop-gate` to hold it to its records |

For a general “make this safe”, propose `--guardrails --undo` and a `--check`.

For the check, read the project's own scripts and CI: pick the quickest command that would catch a broken change,
such as a unit suite with a type check, and run it once now. It gets 9 minutes in all; aim for under two. If it
fails before any change, say so and let the user decide. Repeat `--check` for a second command; never invent one.

## Install

Look first, with `--host codex` in Codex:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks install --host claude --target-dir "{target_dir}" --guardrails --undo --check "npm test" --dry-run
```

Show what will run and which file it goes in, then run it without `--dry-run` once the user agrees. Finish with
the `next_steps` it returns: `hooks self-test` sends each hook sample events and runs the check once, and the user
reviews the hooks in `/hooks`, where Codex skips each one until they trust it.

If the [guard](../nicodeen/references/guardrails.md) is already on, it denies `hooks install --guardrails`, `hooks uninstall` and edits to its
config from an agent. Give the user the command or the config change instead of looking for a way around.

## Say what it does and doesn't do

- The guard reads commands by plain rules and catches honest mistakes. It is no sandbox: scripts, interpreters and MCP
  tools can do what it can't see. Name the [limits](../nicodeen/references/guardrails-limits.md) that matter here,
  and keep the host's permissions and sandbox on.
- A denied call names its rule and what would allow it. To allow a path, remote or branch, the user edits
  `.nicodeen/guardrails.json`.
- The finish check hands a failure back at most three times a turn, then lets the agent stop and tells the user
  what still fails. It also hands back a pass that skipped, deleted or loosened tests, ran fewer than before or
  changed the test script.
- Undo covers the project's files, not databases, deployments or packages; see the [undo skill](../undo/SKILL.md).
- Entries name this machine's paths, so keep them out of shared commits. They follow nicodeen's updates by
  themselves. Details and every option are in the [hooks reference](../nicodeen/references/hooks.md).

To take hooks out, `hooks uninstall --host claude --target-dir "{target_dir}"` removes nicodeen's entries only;
add `--undo`, `--check`, `--rule-briefs` or `--guardrails` to remove just those.
