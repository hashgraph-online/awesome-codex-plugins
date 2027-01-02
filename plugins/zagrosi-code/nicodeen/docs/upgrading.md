# Upgrading from Forge

Forge is now nicodeen: the same plugin under a new name, `nicodeen@zagrosi` instead of `zagrosi-forge@zagrosi`,
from [zagrosi-code/nicodeen](https://github.com/zagrosi-code/nicodeen). Plans, progress and evidence carry over:
Forge-era `.forge/`, `FORGE_META` and `forge-progress.json` still load, and new runs write `.nicodeen/`,
`NICODEEN_META` and `nicodeen-progress.json`.

Once upgraded, Mac users can [enable automatic updates](automatic-updates.md).

## Check saved instructions from before 0.11.0

In Codex, change `$nicodeen:usertest` to `$nicodeen:user-testing`. In Claude Code, change
`/nicodeen:usertest` to `/nicodeen:user-testing`. Run `doc-check` in each project and also
give it the paths of your personal instruction files if you use them. Look for `retired-skill`.
On Mac, run `auto-update install` from the upgraded plugin to [refresh the standalone updater](automatic-updates.md).
The updated runner includes a reminder in its first verified check of 0.11.3 or later. It leaves your instructions alone.

## Let your agent do it

Paste this into Claude Code or Codex:

```text
Upgrade me from Forge (zagrosi-forge@zagrosi) to nicodeen (nicodeen@zagrosi), the same plugin under its new name, from https://github.com/zagrosi-code/nicodeen. Follow these steps in order, and stop to ask me whenever what you find does not match them.

Rules:
- Run only the claude, codex, git and python3 commands below, plus read-only checks. Never edit files under ~/.claude/plugins, ~/.codex/plugins or ~/.codex/.tmp by hand, never use sudo, and never download or run anything else.
- Keep .forge/ folders, forge-progress.json files and FORGE_META blocks: nicodeen still reads them. Never run `team migrate`: moving a shared team board is the team's call.
- Show me each file edit as a diff and wait for my yes before writing it.

1. Look first, change nothing. For each installed host, run `claude plugin list`, `claude plugin marketplace list`, `codex plugin list` and `codex plugin marketplace list`. Read ~/.claude/plugins/installed_plugins.json (under $CLAUDE_CONFIG_DIR if that is set) for every scope and project where zagrosi-forge@zagrosi is installed. Tell me what you found. If the zagrosi marketplace comes from anywhere other than github.com/zagrosi-code/zagrosi-forge, github.com/zagrosi-code/nicodeen or a local clone of one of them, stop.

2. Claude Code:
   claude plugin uninstall zagrosi-forge@zagrosi
   claude plugin marketplace remove zagrosi
   claude plugin marketplace add zagrosi-code/nicodeen
   claude plugin install nicodeen@zagrosi
   An uninstall that reports "not found", or that the plugin is enabled at another scope, is fine. Run the last command only if Forge was installed at user scope. For each project or local install, run `claude plugin install nicodeen@zagrosi --scope project` (or `--scope local`) from that project. A project install changes .claude/settings.json, which the team shares, so ask me first and remind me to commit it.

3. Codex with a git marketplace:
   codex plugin remove zagrosi-forge@zagrosi
   codex plugin marketplace remove zagrosi
   codex plugin marketplace add zagrosi-code/nicodeen
   codex plugin add nicodeen@zagrosi
   If the marketplace is a local clone, run these in it instead: `git remote set-url origin https://github.com/zagrosi-code/nicodeen.git`, `git pull --ff-only`, then `python3 scripts/zagrosi_skills.py self-update --pretty`, which disables the old entry and backs up the Codex config. Pull the same way in any clone that Claude Code loads with --plugin-dir.

4. Instruction files. Search ~/.claude/CLAUDE.md, ~/.claude/rules/, ~/.claude/settings.json, ~/.codex/AGENTS.md and this project's CLAUDE.md, AGENTS.md and .claude/settings.json for the old names, and propose these replacements: zagrosi-forge@zagrosi to nicodeen@zagrosi; /zagrosi-forge:zagrosi-forge to /nicodeen:nicodeen; /zagrosi-forge:zagrosi-<skill> to /nicodeen:<skill>; $zagrosi-forge:zagrosi-<skill> to $nicodeen:<skill>; zagrosi-forge:forge-<agent> to nicodeen:<agent>; zagrosi-code/zagrosi-forge to zagrosi-code/nicodeen. The skills are project, plan, implement, cleanup and debug, and usertest is now user-testing; the agents are reviewer, test-author and user-tester.

5. Check. The plugin lists show nicodeen@zagrosi 0.8.0 or newer, enabled, and no zagrosi-forge, apart from a Codex entry with enabled = false, which is fine. For Claude Code, take nicodeen's installPath from installed_plugins.json and run `python3 "<installPath>/scripts/zagrosi_skills.py" doctor --plugin-root "<installPath>" --pretty`; it should report Status: PASS. If any step fails, stop and show me its output.

6. Tell me what changed, then to restart Claude Code and Codex. On Windows, use `py -3` for `python3`.
```

## Run the commands yourself

Claude Code. Remove the marketplace even if it is pinned to a Forge tag, because an update would keep serving Forge:

```bash
claude plugin uninstall zagrosi-forge@zagrosi
claude plugin marketplace remove zagrosi
claude plugin marketplace add zagrosi-code/nicodeen
claude plugin install nicodeen@zagrosi
```

An uninstall that reports "not found" is fine: the rename already moved the plugin. For a project or local
install, run the last command from that project with `--scope project` or `--scope local`, and commit its
`.claude/settings.json`.

Codex:

```bash
codex plugin remove zagrosi-forge@zagrosi
codex plugin marketplace remove zagrosi
codex plugin marketplace add zagrosi-code/nicodeen
codex plugin add nicodeen@zagrosi
```

From a checkout, where `self-update` disables the old entry without deleting it:

```bash
git remote set-url origin https://github.com/zagrosi-code/nicodeen.git
git pull --ff-only
python3 scripts/zagrosi_skills.py self-update --pretty
```

Restart Claude Code and Codex afterwards.

## New names

| Forge | nicodeen |
| --- | --- |
| `zagrosi-forge@zagrosi` | `nicodeen@zagrosi` |
| `/zagrosi-forge:zagrosi-forge` | `/nicodeen:nicodeen` |
| `/zagrosi-forge:zagrosi-<skill>` | `/nicodeen:<skill>`, for `project`, `plan`, `implement`, `cleanup` and `debug`; `usertest` is now `user-testing` |
| `$zagrosi-forge:zagrosi-<skill>` in Codex | `$nicodeen:<skill>` |
| `zagrosi-forge:forge-reviewer`, `forge-test-author`, `forge-user-tester` | `nicodeen:reviewer`, `test-author`, `user-tester` |

A Forge-era team board moves with [`team migrate`](collaboration.md#move-a-forge-era-board), once, after every
clone has upgraded.

## Undo

Forge 0.7.34, the last Forge release, stays installable from its tag:

```bash
claude plugin uninstall nicodeen@zagrosi
claude plugin marketplace remove zagrosi
claude plugin marketplace add 'zagrosi-code/nicodeen#v0.7.34'
claude plugin install zagrosi-forge@zagrosi
```

In Codex, add the marketplace with `--ref v0.7.34` and run `codex plugin add zagrosi-forge@zagrosi`.
