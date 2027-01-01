# Spellbook Skills

<p align="center">
  <img src="./assets/banner.png" alt="Spellbook Skills - reusable skills, hooks, TDD workflows, and parallel review workflows for daily engineering" width="100%">
</p>

<p align="center">
  <a href="./LICENSE"><img alt="License MIT" src="https://img.shields.io/badge/license-MIT-c99a43"></a>
  <img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-c65c54">
  <img alt="Antigravity plugin" src="https://img.shields.io/badge/Antigravity-plugin-4285F4">
  <img alt="Codex plugin" src="https://img.shields.io/badge/Codex-plugin-16a394">
  <img alt="GitHub Copilot CLI plugin" src="https://img.shields.io/badge/GitHub%20Copilot%20CLI-plugin-5578ff">
  <img alt="Pi package" src="https://img.shields.io/badge/Pi-package-6366F1">
  <img alt="Skills 10" src="https://img.shields.io/badge/skills-10-111820">
</p>

Personal skills library for daily workflows, packaged for Claude Code, Google Antigravity, GitHub Copilot CLI, Codex, and Pi.

[中文说明](./README.zh-CN.md)

## Overview

Spellbook Skills is a collection of agent skills for daily development workflows — covering test-driven development, git worktrees, parallel code review cleanup, API querying, DDD architecture guidance, and more. It also ships **Project Context** rules that inject framework-agnostic `.project_context/` project-memory conventions across supported hosts (see the [Project Context Hook](#project-context-hook) section below).

<p align="center">
  <img src="./assets/workflow.png" alt="Spellbook Skills workflow coverage across TDD loops, git flow, review loops, YApi docs, Java DDD, Project Context Hook, and AGENTS.md" width="100%">
</p>

## Requirements

- Claude Code v1.0.33+
- Google Antigravity (`agy` CLI or Antigravity App) for Antigravity plugin, skill, and rule usage
- GitHub Copilot CLI for Copilot plugin and skill usage
- Codex CLI for Codex plugin and skill usage
- Pi CLI for Pi package, skill, and extension usage

## Install For Claude Code

Interactive Claude Code commands:

```
/plugin marketplace add yyykf/spellbook-skills
/plugin install spellbook-skills@spellbook-marketplace
/reload-plugins
```

Shell commands:

```bash
claude plugin marketplace add yyykf/spellbook-skills
claude plugin install spellbook-skills@spellbook-marketplace --scope user
```

The marketplace name is `spellbook-marketplace`, as declared by `.claude-plugin/marketplace.json`.

## Install For Antigravity

Install directly from GitHub with a single command:

```bash
agy plugin install https://github.com/yyykf/spellbook-skills
```

Or install from a local checkout:

```bash
agy plugin validate .
agy plugin install .
agy plugin list
```

> Note: If Git `core.fsmonitor` is enabled locally, `agy plugin install .` may fail on `.git/fsmonitor--daemon.ipc` because `agy` copies the directory verbatim. Export a clean tree first (e.g. `mkdir -p /tmp/spellbook-skills && git archive HEAD | tar -x -C /tmp/spellbook-skills && agy plugin install /tmp/spellbook-skills`), or install via the GitHub URL above.

Antigravity reads `.antigravity-plugin/plugin.json` and automatically loads all shared `skills/` plus `rules/AGENTS.md` (persistent `.project_context/` project-memory rules, compaction-proof and inherited by subagents).

> Note: Running `agy plugin validate .` on this multi-host repository reports two expected warnings for `AGENTS.md` (repo contributor instructions) and `hooks/hooks.json` (Claude/Codex hook config). They are intentionally ignored by Antigravity and do not affect installation or runtime loading.

## Install For GitHub Copilot CLI

GitHub Copilot CLI can install the same remote marketplace and reuses `.claude-plugin/plugin.json` to load `skills/`.

```bash
copilot plugin marketplace add yyykf/spellbook-skills
copilot plugin install spellbook-skills@spellbook-marketplace
```

To update later:

```bash
copilot plugin marketplace update spellbook-marketplace
copilot plugin update spellbook-skills@spellbook-marketplace
```

## Install For Codex

Install the Codex plugin marketplace and plugin:

```bash
codex plugin marketplace add yyykf/spellbook-skills
codex plugin add spellbook-skills@spellbook-marketplace
```

No separate agent-role installation is required: `simplify` dispatches Codex's built-in `spawn_agent` directly using the inline checklists under `skills/simplify/references/`.

## Install For Pi

Install the whole package (skills + Project Context extension) with a single command:

```bash
pi install git:github.com/yyykf/spellbook-skills
```

Or, from a local checkout, use the local path (no copy, updates follow git pull):

```bash
pi install /path/to/spellbook-skills
```

Pi loads the package's `skills/` directory and the `extensions/pi/project-context.ts` extension declared in `package.json` (`pi` manifest). The extension injects the `.project_context/` project-memory conventions at session start and after compaction — see the [Project Context Hook](#project-context-hook) section below.

If you previously configured the `skills` array in `~/.pi/agent/settings.json` to point at a local checkout of this repo, you can remove that entry after installing the package. No separate Pi agent installation is required: `simplify` uses inline reviewer checklists with built-in subagents.

## Usage

After installation, invoke skills by name (or plugin-namespaced slash command on hosts that use namespaces, e.g., `/spellbook-skills:<skill-name>` in Claude Code, `/<skill-name>` in Antigravity):

```
/spellbook-skills:<skill-name>
```

## Skills

| Skill | Description |
| --- | --- |
| `using-git-worktrees-lite` | Create a worktree from the current branch with build/compile verification only (no tests) |
| `finishing-a-development-branch-lite` | Use build/compile verification as the completion gate, then merge/PR/keep/discard and clean up the worktree |
| `reviewing-gitlab-mr-comments` | Review GitLab MR comments via glab, summarize feedback, and propose a checklist or plan before execution |
| `yapi-skill` | Read and write YApi without running an MCP server: search interfaces, fetch interface details, and sync (upsert) one interface's docs from an OpenAPI contract via Python scripts (dry-run by default) |
| `simplify` | Review changed code for reuse, quality, efficiency, and altitude (root-cause depth) with four parallel review passes using inline reviewer checklists and each host's built-in subagents, then fix issues found |
| `ddd-best-practices` | DDD architecture best practices for Java/Spring Boot — layering decisions, domain modeling, code templates, test strategy, review checklists, and MVC-to-DDD migration |
| `test-driven-development` | Red-green-refactor TDD discipline with Kent Beck's Tidy First (structural vs behavioral changes) and a Canon test list; language-agnostic core, with per-language notes for Java/TS/Python/Go/Rust |
| `git-commit` | Prepare Git commits from the real diff: read repo rules first, choose atomic splits, run lightweight checks, and generate Conventional Commit messages. Emoji is opt-in via `--emoji` after `type(scope):` |
| `git-merge-request` | One-shot commit + push + create merge request, supporting both GitHub Pull Requests and GitLab Merge Requests with auto-detected platform and repo-template-aware descriptions |
| `agents-md-improver` | Maintain concise AGENTS.md-based project instructions: audit current guidance, capture session learnings, and migrate useful CLAUDE.md rules into shared agent instructions |

## Project Context Hook

An **optional** project-memory rule injection that provides framework-agnostic `.project_context/` conventions across main sessions and subagents. It is an enhancement — not a required step for using the plugin skills.

- **Claude Code**: works automatically once the plugin is enabled via `hooks/hooks.json`, including subagent starts — nothing to install.
- **Antigravity**: works automatically once the plugin is enabled via `rules/AGENTS.md` (persistent rules, compaction-proof and inherited by subagents) — nothing to install.
- **Codex 0.137.0+**: auto-loads this plugin's `hooks/hooks.json` once the plugin is enabled, including subagent starts. Run `/hooks` once in Codex to trust it.
- **Pi**: comes with the package — the `extensions/pi/project-context.ts` extension injects the rules at session start and after compaction, in the main session and in sub-agent sessions alike. Nothing to install beyond `pi install`.
- **Copilot / older Codex fallback**: the installer defaults to Copilot personal instructions only; older Codex releases, or setups that explicitly want `~/.codex/hooks.json`, should opt into the fallback target. No clone required:

  ```bash
  script="$(mktemp)"
  trap 'rm -f "$script"' EXIT
  curl -fsSLo "$script" https://raw.githubusercontent.com/yyykf/spellbook-skills/main/scripts/install-project-context-hook.sh
  bash "$script" install                                      # Copilot (default)
  bash "$script" install --target auto                        # auto-detect older Codex fallback
  bash "$script" install --target codex-fallback              # older Codex fallback
  ```

  On Windows, use the `install-project-context-hook.ps1` installer instead (see the guide below). From a local checkout you can run `python3 hooks/install.py install`; for older Codex fallback you can first try `python3 hooks/install.py install --target auto`, or use `--target codex-fallback` when confirmed. For Codex fallback installs, start Codex afterward and run `/hooks` once to trust the hook.

See [docs/project-context-hook.md](./docs/project-context-hook.md) for the full guide — install / uninstall, per-platform differences, and design notes.

## Roadmap

- Add more workflow skills as they mature

## License

MIT. See [LICENSE](./LICENSE).

## Contributing

Issues and PRs are welcome. Keep changes small and focused.

## Acknowledgments

- This repository is adapted from [superpowers](https://github.com/obra/superpowers). Thanks to the original project for the skill framework and workflow design.
- The `ddd-best-practices` skill draws on ideas and practices from [xfg-ddd-skills](https://github.com/fuzhengwei/xfg-ddd-skills). Thanks for the inspiration.
- The `agents-md-improver` skill is inspired by Anthropic's [claude-md-management](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/claude-md-management), adapted for AGENTS.md-compatible coding agents.
- The `test-driven-development` skill combines [superpowers](https://github.com/obra/superpowers)' TDD skill with Kent Beck's *Tidy First* and *Canon TDD* (from his *Augmented Coding: Beyond the Vibes* and *Canon TDD* posts). Thanks to both.
