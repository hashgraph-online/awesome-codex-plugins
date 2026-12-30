---
name: undo
description: Undo what Claude Code or Codex changed, or recover deleted and lost files. Takes back the last turn, one file, part of a file or one build section, and finds discarded work in saved states, Git, session records and editor history. Use when asked to undo, revert, roll back, restore or recover changes or files. Not for reverting a pushed commit, a deploy or a database change.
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

# Undo an agent's changes and recover files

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

nicodeen saves a project's files before each prompt and each shell command that can discard work, where its undo
hooks run, and after each section of a build. These states sit beside the Git history. Going back changes files
only, never a commit, branch, stash or the index, and saves the present first, so it can be taken back too.

## Take changes back

Look first. This changes nothing, and without a number it picks the start of the last turn that changed files:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" undo show --target-dir "{target_dir}"
```

Compare `changed`, `back` (files that return) and `removed` (files new since then) with what the user wants gone.
If the list also holds their own edits or another session's work, limit it with `--path`, or ask. Then run its
`next_command`. Say which files went back, what `kept` left alone and why, and the `take_back` command. On
`undo-incomplete`, close what holds the files it names and run its `next_command`, which goes on from there.

| The user wants | Do |
|---|---|
| The last turn gone | `undo show`, then its `next_command` |
| One file or folder back | Add `--path "src/cart.py"`; repeat it for more |
| Part of a file back | `undo show --path "src/cart.py" --diff`, then edit by hand: `-` lines are the present, `+` lines the saved state |
| A `.env` or another file Git ignores | Name it with `--path`; otherwise undo only brings back a deleted one |
| An earlier point | Find it in `undo list`, which shows what changed after each state, and pass its number |
| The last version that worked | `undo show --passed`: the newest state that passed the [finish check](../guardrails/SKILL.md) |
| One build section gone | The state from before it, `after <previous section>`; later sections go too |
| The undo itself gone | The `take_back` command |
| A commit gone | Offer `git revert <commit>`; never reset or force a branch for it |

An undo reaches the project's files only. When the turn also installed packages, ran a migration, changed a
database, pushed, deployed or wrote outside the project, say what remains and how to reverse it. If a dependency
manifest went back, offer to reinstall. In a nicodeen build, `status --path "{planning_dir}"` then names the
receipts that no longer match; verify those sections again.

## Find lost work

When no state holds a file, or it was lost before the hooks ran, look everywhere this computer may keep it:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" undo find "src/cart.py" --target-dir "{target_dir}"
```

Pass a path, a folder, a bare name or a quoted glob. It reads saved states, Git's reflogs, stashes and lost commits,
the session records of Claude Code and Codex, and the local history of VS Code and its relatives, then copies the
versions into a new folder outside the project: of each file the newest 20 and one from each recent day, or all with
`--limit 0`. Give the user each version's time and source, and copy the one they choose into place. `unnamed` holds
content that was staged and never committed, without its name: search it for a line they remember. If nothing turns
up, suggest an editor window that is still open, JetBrains' Local History, or a Time Machine or cloud backup. Copies
may hold secrets: never print a `.env`, and offer to delete the folder afterwards.

## Save states from now on

`undo-nothing-saved` means no state exists here. Offer the hooks, and install them only on the user's yes, with
`--host codex` in Codex, which then asks the user to trust them in `/hooks`:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks install --host claude --undo --target-dir "{target_dir}"
```

Before risky work, `undo save --label "before the rename"` saves one by hand. In a Git project a build saves its
own sections without hooks.

- States last 14 days, at most 200 of them, in the local folder the answers name as `store`. It may hold small
  Git-ignored files such as `.env`; deleting that folder removes every state.
- Files over 20 MB, ignored folders such as `node_modules`, the agent's own settings and repositories nested in the
  project are not saved. A nested repository needs hooks of its own.
- Codex's sandbox can keep the Git folder read-only. On `undo-store-closed`, run the same command again with the
  user's approval.
- `undo-files-moving` means something is still writing, such as a dev server or another session: stop it first.
