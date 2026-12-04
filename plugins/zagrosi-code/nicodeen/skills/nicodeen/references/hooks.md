# Project hooks

Opt-in hooks for Claude Code and Codex. Each one runs nicodeen's helper, which answers from the
run's records, never from a model. Install them only when the user asks.

| Hook | Claude Code | Codex | Answer |
|---|---|---|---|
| `permission` | `PermissionRequest`, matcher `Bash` | `PermissionRequest`, matcher `^Bash$` | Allow, or no decision |
| `compact` | `SessionStart`, matcher `compact` | `SessionStart`, matcher `^compact$` | The resume brief |
| `scope` | `UserPromptSubmit` | `UserPromptSubmit` | One scope line |
| `stop` (opt-in) | `Stop` | `Stop` | Block once, or nothing |

- **Permission.** Allows a command only when its words are exactly `python3`, the helper path
  this hook runs, and `status`, `next-section`, `team status` or `resume`, then any arguments.
  On Windows, `python` and `py -3` also count. Any shell metacharacter, expansion, glob,
  comment, redirection, chaining, control character or unbalanced quote means no decision,
  and so does any other subcommand or helper. The hook never denies, and deny rules still
  apply. It runs only when the host would otherwise ask.
- **Compaction brief.** After compaction, it adds the section, its stage, the next action,
  owned files, open rulings (unproven sections included) and the `status` command, in at most
  4,000 characters (about 1k tokens). `resume --planning-dir "{planning_dir}"` prints the same
  brief. PostCompact hooks can't add context on either host, so the brief uses
  `SessionStart(compact)`.
- **Scope line.** Each prompt gets `nicodeen scope: <section> owns <files> (run <planning_dir>).`
  A blocked or disputed section adds that it is unproven until the user rules. The line is
  omitted when no section is active.
- **Stop gate.** This hook is off unless installed with `--stop-gate`. It blocks a stop when a
  pending record, a completion `status` no longer counts, saved progress or a receipt names a
  section that isn't recorded, when a receipt is stale, or when every section is recorded but the
  final integration receipt is missing or the whole-change rulings don't yet declare each section
  recorded with a deferred review. The reason ends with the exact postflight command. It
  doesn't block again while the host reports `stop_hook_active`, and it stays silent for
  state-first, Direct and detached runs.
- Blocked and disputed sections are recorded outcomes waiting for the user's ruling, so the Stop
  gate never blocks on them, nor on the integration receipt while they exist. It adds a one-line
  `systemMessage` naming them, which both hosts show as a warning.

Only the Stop gate blocks. Without a run, every hook prints nothing. On a read error, a
hook exits 1, which both hosts report and move past; no hook exits 2.

## Install

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks install --host claude --planning-dir "{planning_dir}" --target-dir "{target_dir}" --dry-run
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks install --host claude --planning-dir "{planning_dir}" --target-dir "{target_dir}"
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks self-test --host claude --target-dir "{target_dir}"
```

- Show the user the `--dry-run` content first. It's the exact file text, and `--dry-run` writes
  nothing.
- `--host claude` merges into `.claude/settings.json`; `--host codex` writes `.codex/hooks.json`.
  Other settings and hooks stay as they were. A reinstall replaces only nicodeen's entries,
  Forge-era ones included.
- Add `--stop-gate` to include the Stop gate.
- `hooks uninstall --host <host> --target-dir "{target_dir}"` removes only nicodeen's entries,
  Forge-era ones included.
- Install refuses user configuration (`~/.claude`, `$CLAUDE_CONFIG_DIR`, `~/.codex`,
  `$CODEX_HOME`), a symbolic link or junction anywhere on the settings path, a planning directory
  without a run (`no-forge-run`), and files that aren't a JSON object of hook lists.
- These are project hooks, not plugin hooks. Plugin hooks would run in every session, and on
  Codex they would bar directory listing.
- `hooks self-test` runs each installed entry with sample events and compares its output with
  the answer nicodeen computes from the same records. It refuses entries whose run is gone
  (`no-forge-run`), and fails when an entry differs from a fresh install or a core hook is missing.

## Trust and updates

- Claude Code runs project hooks only after the folder's workspace trust is accepted. Check
  them with `/hooks`.
- Codex trusts each hook by hash. It skips new or changed hooks until you review them in
  `/hooks`.
- Entries name this machine's helper path and planning directory, so keep them out of shared
  commits. An update, replacing a Forge-era install, or a new run moves those paths: run
  `hooks install` again (Codex then needs a new review) and `hooks self-test`.
- Until then, a stale entry exits 1 and the host reports a hook error.

## Sources

- Claude Code hooks (events, JSON input and output, exec form, workspace trust):
  https://code.claude.com/docs/en/hooks
- Claude Code plugin root changes on update: https://code.claude.com/docs/en/plugins-reference
- Codex hooks (`.codex/hooks.json`, events, hash trust, `/hooks`): https://developers.openai.com/codex/hooks
