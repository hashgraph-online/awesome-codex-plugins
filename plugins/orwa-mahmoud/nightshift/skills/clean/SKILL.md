---
name: clean
description: Preview, and on the owner's yes remove, the leftovers of temporary files that finished, stopped or filed runs no longer need; never touches records or worktrees.
license: MIT
metadata:
  internal: true
---

Clean up the host-opened project's disposable leftovers with Cleaner.

Resolve the installed plugin root to an absolute `$NIGHTSHIFT_PLUGIN_ROOT` — `${CLAUDE_PLUGIN_ROOT}`
on Claude Code, `$PLUGIN_ROOT` on Codex when set, otherwise the absolute path this skill was
attached from (`skills/clean/SKILL.md`). Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"` — native Windows: `& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"`
in the PowerShell tool, same verbs. `ns bind` prints the resolved workspace and `NS`; `ns path <key>`
prints where this workspace keeps a file.

Preview first. It changes nothing:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" clean
```

Add `--run <name>` for one run. Show the owner each `candidate` (path, size, why it may go), each
`skipped` line with its reason, every `worktree` line (Cleaner never removes a worktree: name its
branch and changes for the owner to review), and the reclaimable total. A run that stopped with
work open is not finished, so its scratch stays.

Remove only on the owner's yes:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" clean --apply
```

The apply checks every candidate again under the site lock, removes only what is still the same
file and still takeable, and records the pass in each covered run's shift log. Report what was
removed, what failed and why, and what was left because it changed. Running it again is safe and
finds nothing more. Never delete runtime files by hand.

Automatic sweeps are the owner's setting: the rules file's `cleanup` block takes `after`
(`completion` or `archive`), `mode` (`preview` or `apply`), `paused`, `exclude` (keys),
`categories` (releases) and `keepDays`. A cleanup schedule runs Cleaner on a cadence with no agent.
None runs unless the owner sets it.
