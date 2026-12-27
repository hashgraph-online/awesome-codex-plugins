# Project hooks

Opt-in hooks for Claude Code and Codex; install them only when the user asks. Each one runs nicodeen's helper,
which answers from records, plain rules or the user's own command, never from a model.

| Hook | Claude Code | Codex | Answer |
|---|---|---|---|
| `permission` | `PermissionRequest`, matcher `Bash` | `PermissionRequest`, matcher `^Bash$` | Allow, or no decision |
| `compact` | `SessionStart`, matcher `compact` | `SessionStart`, matcher `^compact$` | The resume brief |
| `scope` | `UserPromptSubmit` | `UserPromptSubmit` | One scope line |
| `stop` | `Stop` | `Stop` | Block once, or nothing |
| `guard` | `PreToolUse`, matcher `^(Bash\|PowerShell\|Read\|Grep\|Write\|Edit\|MultiEdit\|NotebookEdit)$` | `PreToolUse`, matcher `^(Bash\|apply_patch)$` | Deny, or nothing; see [Guardrails](guardrails.md) |
| `undo` | `UserPromptSubmit` | `UserPromptSubmit` | Nothing; saves the files, see [Undo](#undo) |
| `undo-command` | `PreToolUse`, matcher `^(Bash\|PowerShell)$` | `PreToolUse`, matcher `^Bash$` | Nothing; saves the files |
| `check-start` | `UserPromptSubmit` | `UserPromptSubmit` | Nothing; notes the files |
| `check` | `Stop` | `Stop` | Hand a failing check back, or nothing; see [Finish check](#finish-check) |
| `brief` | `PostToolUse`, matcher `^(Read\|Bash)$` | `PostToolUse`, matcher `^(Bash\|apply_patch)$` | The rules for the files read; see [Rule briefs](#rule-briefs) |
| `brief-reset` | `SessionStart`, matcher `compact` | `SessionStart`, matcher `compact` | Nothing; files get briefs again |

- **`permission`** allows a command made of `python3`, this hook's helper (or another version's in the same plugin
  cache) and `status`, `next-section`, `team status` or `resume`, with any arguments. Windows also takes `python`
  and `py -3`. Shell syntax, an unquoted backslash or a quoted first word means no decision.
- **`compact`** adds the section, its stage and next action, `status` warnings, owned files, open rulings and
  the `status` command, in at most 4,000 characters. `resume --planning-dir "{planning_dir}"` prints the same
  brief.
- **`scope`** adds `nicodeen scope: <section> owns <files> (run <planning_dir>).` to each prompt while a section
  is active, and says when a blocked or disputed one awaits the user's ruling. It never reads the whole project.
- **`stop`** blocks when a started section isn't recorded, a receipt is stale, or every section is recorded but
  the integration receipt or a deferred review's rulings are missing. The reason ends with the command to run.
  It passes while the host reports `stop_hook_active` and in state-first, Direct and detached runs. Blocked and
  disputed sections only get a `systemMessage`.

Without a run, `compact`, `scope` and `stop` print nothing. On an error, `stop` blocks, also when a prepared team
plan no longer validates or the project takes over 50 seconds to read, and `guard` denies, or exits 2 when it can't
start, which blocks the call. The other hooks exit 1, which hosts report and move past. After 20 seconds, `compact`
can only name `status` as next action.

## Install

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks install --host claude --planning-dir "{planning_dir}" --target-dir "{target_dir}" --dry-run
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks install --host claude --planning-dir "{planning_dir}" --target-dir "{target_dir}"
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks self-test --host claude --target-dir "{target_dir}"
```

Show the user the `--dry-run` `content`, the exact file text, before writing it. `--pretty` before `hooks`
prints text instead of JSON.

| Option | Effect |
|---|---|
| `--host claude` | Merges into `.claude/settings.json` |
| `--host codex` | Writes `.codex/hooks.json` |
| `--planning-dir` | Installs `permission`, `compact` and `scope` for that run |
| `--stop-gate` | Adds `stop` |
| `--guardrails` | Adds `guard`, alone or with the others |
| `--rule-briefs` | Adds `brief` and `brief-reset`; `--brief-session-limit N` sets their limit |
| `--undo` | Adds `undo` and `undo-command` |
| `--check COMMAND` | Adds `check-start` and `check`; repeat it for more commands |

- Install replaces only nicodeen's entries, Forge-era ones included. Follow `next_steps`.
- `hooks uninstall --host <host> --target-dir "{target_dir}"` removes nicodeen's entries, counted in
  `removed_entries`. Add `--guardrails`, `--rule-briefs`, `--undo` or `--check` to remove only those.
- `hooks self-test` sends each installed entry sample events and compares its answers with nicodeen's own. It
  fails when an entry differs from a fresh install or part of a set is missing. `last_called` is when the host itself
  last ran each one; null once the agent has worked there means the host skips it.

| Refusal | Cause |
|---|---|
| `nothing-to-install` | No option names a hook |
| `check-not-one-line` | `--check` was empty or held a line break |
| `undo-cannot-save`, `check-cannot-start` | The project's files could not be saved, so nothing was installed |
| `stop-gate-needs-planning-dir` | `--stop-gate` without `--planning-dir` |
| `brief-limit-needs-rule-briefs` | `--brief-session-limit` without `--rule-briefs` |
| `no-forge-run` | The planning directory holds no run |
| `no-resume-brief` | The run has no brief: a plan without saved progress, or a detached root |
| `unquotable-path` | Codex on Windows can't pass a path or check holding `"`, `%` or `!`; put the check in a script |
| `other-copy-runs` | The entries run another copy of nicodeen; run the self-test command it gives |

Install also refuses user configuration (`~/.claude`, `$CLAUDE_CONFIG_DIR`, `~/.codex`, `$CODEX_HOME`), a
symbolic link or junction on the settings path, and a file that isn't a JSON object of hook lists.

## Trust and updates

- Claude Code runs [project hooks](https://code.claude.com/docs/en/hooks) once the folder's workspace trust is
  accepted. Codex trusts [each hook](https://developers.openai.com/codex/hooks) by hash and skips a new or
  changed one until you review it. Check both in `/hooks`.
- Installed hooks follow updates. An entry installed from a plugin cache names its folder with `*` for the
  version, as in `~/.codex/plugins/cache/zagrosi/nicodeen/*/scripts/…`, and runs the newest complete one, or one
  Claude Code marked as replaced (`.orphaned_at`) when no other is left. Its text stays the same, so Codex keeps
  its trust. An entry installed from a checkout runs that copy.
- Run `hooks install` again for a new run, a moved checkout, or an entry a release before 0.9.13 installed,
  which stops once an update removes its version. In a Git project, `team status` finds such entries and gives
  the command as `hooks_notice`. Codex then asks for a new review.
- Without a copy to run, or with a `python3` that is too old, the guard blocks every call it checks and the
  other hooks exit 1. Run `hooks uninstall` before you remove nicodeen.
- Entries name this machine's paths, so keep them out of shared commits.

## Undo

`undo` and `undo-command` silently save the whole work tree before each prompt and shell command that can
discard work, such as `rm`, `mv`, `git checkout` or `>`. The [undo skill](../../undo/SKILL.md) goes back to these
states. They live in `nicodeen/undo` inside the Git folder, shared by its worktrees, or in `.nicodeen/undo` without
Git. A session in a linked worktree, or in a repository inside the project, has that checkout saved too. Install
takes the first state and names the folder in `undo_store`, and what is left out in `undo_left_out`; uninstall
keeps them.

## Finish check

`--check "npm test"` installs `check-start`, which notes the files each prompt finds, and `check`. When the agent stops
after a turn that changed more than Markdown, `check` runs the command in the project, or in the session's linked
worktree, for up to 9 minutes. A pass is a state `undo restore --passed` can go back to.

- **Handed back, at most 3 times a turn:** a failure, with the end of the output; a run of no tests, or of fewer than at
  the last pass; and a pass whose change skipped, deleted or loosened tests, changed the test script or silenced a checker.
- **Let through:** a stop in plan mode, or without a change since the prompt or the last answer. The user then sees what
  still fails, as after the third failure or a timeout. The check waits for background agents.
- `hooks self-test` runs the command once and reports a failure in `check_fails_now`.

## Rule briefs

The `brief` hook adds the [rules](../../../docs/rules.md) that govern each file the agent reads, as
[`rules select`](../../../docs/rules.md#selecting-rules) picks them. It only adds context.

- **When.** In Claude Code, after `Read` and after a `Bash` call that is one `cat`, `head`, `tail`, `sed -n`,
  `grep` or `rg` naming its files literally. In Codex, after the same shell reads and an `apply_patch`, but not
  after `Read`. A command with shell syntax, an unquoted special character or over 4,096 characters gets none:
  quote ranges, as in `sed -n '1,20p' FILE`. Neither does a path that leaves the project.
- **What.** At most 8 rules per file, cut to 600 characters each, then `+N more:` with the command listing them
  all, within 4,000 characters. The user sees a line such as `nicodeen brief: 2 rules for src/jobs/retry.py.`
  The rules quote the repository, not the user, and grant no permission.
- **How often.** Once per file while its rules stay the same, and again after compaction. The main agent and
  each subagent get 48,000 characters per session; `--brief-session-limit` changes that, with 0 for no limit,
  and a reinstall keeps it (`brief_session_limit`). At the limit, one notice names `rules select`.
- **Records.** One file per session and agent in `.nicodeen/briefs/`, the newest 256, which ignores itself in
  Git.
- **Why a file got a brief or none:** start the host with `NICODEEN_BRIEF_DEBUG=1`; Claude Code shows it only with
  [debug logging](https://code.claude.com/docs/en/hooks#debug-hooks) on.
