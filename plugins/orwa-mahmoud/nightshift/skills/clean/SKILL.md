---
name: clean
description: Preview, and on the owner's yes remove, the leftovers of temporary files that finished or filed shifts no longer need; never touches records or worktrees.
license: MIT
metadata:
  internal: true
---

Clean up the host-opened project's disposable leftovers with Cleaner.

Resolve `$NIGHTSHIFT_PLUGIN_ROOT` to the copy this host installed, as an absolute path:
`${CLAUDE_PLUGIN_ROOT}` on Claude Code, `${CURSOR_PLUGIN_ROOT}` on Cursor, `$PLUGIN_ROOT` on Codex when
set, otherwise the plugin folder this skill was loaded from, which holds `skills/clean/SKILL.md`. A copy
another host installed is the wrong runtime. Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; on native Windows that is
`& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"` in the PowerShell tool, with the same verbs. It finds the
host and the workspace; `ns bind` prints them, and `ns clean --help` explains the command.

Preview first. It changes nothing:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" clean
```

Add `--shift <name>` for one shift. Show the owner each `candidate` (path, size, why it may go), each
`skipped` line with its reason, every `worktree` line, and the reclaimable total. A paused shift is not
finished, so its scratch stays.

Remove only on the owner's yes:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" clean --apply
```

The apply checks every candidate again under the site lock, removes only what is still the same
file and still takeable, and records the pass in each covered shift's log. Report what was
removed, what failed and why, and what was left because it changed. Running it again is safe and
finds nothing more. Never delete runtime files by hand.

**Worktrees are not Cleaner's.** A Builder's merged worktree leaves by itself during the shift, and Archive
tries the rest. For one that stays, `ns release-worktrees --shift <name> --check` says why, such as changes
not committed, a program at work in it, or work not merged; once that is put right, the same command without `--check` removes it and
keeps its branch. Never remove one by hand.

Automatic sweeps are the owner's setting: the rules file's `cleanup` block takes `after`
(`completion` or `archive`), `mode` (`preview` or `apply`), `paused`, `exclude` (keys),
`categories` (releases) and `keepDays`. A cleanup schedule runs Cleaner on a cadence with no agent.
None runs unless the owner sets it.
