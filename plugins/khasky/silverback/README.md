![Silverback](.github/banner.jpg)

# Silverback

[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE) [![Emojery](https://api.emojery.app/badge/github/khasky/silverback.svg)](https://emojery.app/react?t=github/khasky/silverback)

> [!NOTE]
> Silverback continues **[khasky/awesome-agents-md](https://github.com/khasky/awesome-agents-md)**, now archived. Coming from the `awesome-agents-md` plugin: uninstall it and install `silverback` as shown in [Install as a plugin](#install-as-a-plugin).

A ruleset in the [AGENTS.md](https://agents.md) format for AI coding agents: Claude Code, Codex, Gemini CLI, Qwen Code, Kimi Code, Copilot CLI, Cursor and others. One always-loaded core plus modules in `rules/` that load on demand. It is stack-agnostic and needs nothing extra installed.

The core covers concise communication, a coding discipline that stops at the smallest correct diff, a hard verification gate before any "done" claim, and commit proposals with no assistant traces. It stays under 200 instruction lines and 32 KiB (CI-enforced): models follow roughly 150 to 200 instructions reliably ([IFScale](https://arxiv.org/abs/2507.11538)), and Codex truncates project instructions past 32 KiB.

## Repository layout

```text
AGENTS.md     # the core ruleset, always loaded
rules/        # on-demand modules; rules/INDEX.md lists each with its trigger
hooks/        # the plugin hooks, each as .sh and .ps1 (Hooks below)
commands/     # /silverback:guard and /silverback:rules
assets/       # the plugin icon
evals/        # the benchmark and the trap tasks it scores (docs/benchmark.md)
scripts/      # lint.py, every gate CI runs, and the optional pre-commit hook
docs/         # manual import notes, benchmark, sources
llms.txt      # index of the core and every module for LLMs
```

Plugin manifests live in `.claude-plugin/`, `.codex-plugin/`, `.github/plugin/`, `.grok-plugin/`, `plugin.json` (Agent Plugins 1.0), `gemini-extension.json`, `qwen-extension.json` and `kimi.plugin.json`.

## Install as a plugin

The plugin loads `AGENTS.md` into the agent's instructions; Claude Code, Codex, GitHub Copilot CLI, Qwen Code and Kimi Code also get the [hooks](#hooks). Pick the plugin or the manual import, not both: both put the core in context twice. The `khasky` marketplace also lists [Agent Skills](https://github.com/khasky/agent-skills) (`agent-skills@khasky`), so one `marketplace add` serves both plugins.

| Agent | Install | Update | Uninstall |
|---|---|---|---|
| Claude Code | `/plugin marketplace add khasky/silverback`, then `/plugin install silverback@khasky` | `/plugin marketplace update khasky`, or turn on auto-update under `/plugin` → Marketplaces | `/plugin uninstall silverback@khasky` |
| Codex | `codex plugin marketplace add khasky/silverback`, then `codex plugin add silverback@khasky` | `codex plugin marketplace upgrade khasky`, then the `add` again | `codex plugin remove silverback@khasky` |
| Gemini CLI | `gemini extensions install https://github.com/khasky/silverback` (add `--auto-update` to follow the repository) | `gemini extensions update silverback` | `gemini extensions uninstall silverback` |
| Qwen Code | `qwen extensions install https://github.com/khasky/silverback` | `qwen extensions update silverback` | `qwen extensions uninstall silverback` |
| Kimi Code | `/plugins install https://github.com/khasky/silverback/tree/main`, then `/reload` | Reinstall from the same URL, then `/reload` | `/plugins remove silverback` |
| GitHub Copilot CLI | `copilot plugin marketplace add khasky/silverback`, then `copilot plugin install silverback@khasky` | `copilot plugin update silverback` | `copilot plugin uninstall silverback` |

## Hooks

Each hook is a `.sh` and `.ps1` pair in `hooks/`. The last column names the switch that turns the hook off or changes what it does; [Switches and commands](#switches-and-commands) lists them all.

| Hook | Runs | Does | Switch |
|---|---|---|---|
| `load-core` | at session start | puts the core `AGENTS.md` in context | `rules` |
| `guard` | before every shell command | blocks destructive commands, asks about risky ones | `push`, `delete`, `history`, `attribution` |
| `guard-files` | before every file edit | asks about an edit to agent, memory or git files | `agents`, `memory`, `git` |
| `verify` | after edits and commands, and at the end of a turn | sends back a turn that edited files and ran no check after | `verify` |
| `compact` | before Claude Code, Qwen Code or Grok Build compacts the conversation | tells the summary what to keep | `rules` |
| `subagent` | when a subagent starts | gives it the core's Boundaries, Security and Verification sections; a built-in agent that only reads (Explore, Plan) gets the last two | `rules` |
| `guard-switch` | on every prompt | answers `/silverback:guard` and `/silverback:rules` | none |

### guard

Blocks, whatever the switches say (run these yourself when you want them):

- printing the environment (from the shell or an interpreter one-liner), a secret variable, a secrets file (`.env`, `.netrc`, a private key; `.env.example` passes) or a CLI's stored token (`gh auth token`);
- a recursive delete of `/`, `~`, `.` or `.git`;
- overwriting a disk (`dd of=/dev/`, `mkfs`, `Format-Volume`);
- discarding uncommitted or stashed work (`git reset --hard`, `git checkout -- .`, `git restore .`, `git clean -f`, `git stash drop`);
- a deleted remote branch, a mirror push or `filter-repo`, and a force push on Codex, Kimi Code and Copilot CLI;
- skipping git hooks (`--no-verify`, `commit -n`, a `core.hooksPath` override, `HUSKY=0`);
- `DROP`/`TRUNCATE`, or `DELETE` without `WHERE`;
- a downloaded script piped into a shell.

Asks you first:

| Command | Switch |
|---|---|
| `git push` | `push` |
| a force push (`--force`, `--force-with-lease`, `+branch`) | always on |
| any other recursive delete | `delete` |
| a history rewrite: `commit --amend`, `rebase`, `branch -D` | `history` |
| a commit whose `Co-Authored-By` names an AI agent (a human co-author passes) | `attribution` |
| a command the guard cannot read | always on |

### guard-files

Asks you first about an edit to one of three kinds of file:

| Switch | Files |
|---|---|
| `agents` | `AGENTS.md`, `CLAUDE.md` and the instruction, rule, settings, hook, skill and MCP files of other coding agents |
| `memory` | `MEMORY.md`, memory directories and memory banks |
| `git` | `.gitignore`, `.gitattributes`, `.gitmodules`, `CODEOWNERS`, `.git/`, git hook and pre-commit configs, CI workflows |

It also asks about an edit whose target it cannot read, unless all three switches are off. Coverage depends on the client's edit tools and recognized paths. The guard also covers Silverback's own rules, hooks, scripts and plugin manifests when it recognizes the plugin root. Shell writes and unrelated project folders can fall outside this hook. Keep the core approval rule in force even when no prompt appears.

### verify

An edit marks the session as needing verification. A new prompt or an explicitly successful check clears the marker. In the default mode, a failed or missing check prompts once at turn end. A recognized check without an exit status or success signal produces a notice. Installing a test runner (for example, `npm install jest`) does not count. Confirm coverage and read the result before claiming success.

### compact

Asks the summary to keep the task and the user's constraints, the files changed, each check with its command and result, and what is still open, verbatim for commands, paths and errors.

## Switches and commands

| Switch | Values | Off or other value means |
|---|---|---|
| `push` | `on`, `off` | `git push` goes through without the guard asking |
| `delete` | `on`, `off` | a recursive delete goes through without the guard asking |
| `history` | `on`, `off` | `commit --amend`, `rebase` and `branch -D` go through without the guard asking |
| `agents` | `on`, `off` | edits to agent files go through without asking |
| `memory` | `on`, `off` | edits to memory files go through without asking |
| `git` | `on`, `off` | edits to git files go through without asking |
| `attribution` | `on`, `off` | the core goes out without its rule against an assistant trace in commits, and a commit naming an AI agent as co-author goes through without the guard asking |
| `verify` | `on`, `observe`, `off` | `observe` logs the turn to `~/.silverback/verify.log` instead of sending it back; `off` does neither |
| `rules` | `on`, `lite`, `off` | `lite` loads only Boundaries, Security, Verification and Commits, in one part, for a small model or a tight token budget; with `off`, `load-core`, `subagent` and `compact` print nothing; every guard keeps its own switch |

Every switch starts `on`. A call a switch lets through still goes through your agent's usual permission settings; the block list stays on.

Two commands set the switches. The `guard-switch` hook answers them itself, without a model turn:

```text
/silverback:guard                          show every guard switch
/silverback:guard <switch> on|off          push, delete, history, agents, memory, git, attribution
/silverback:guard verify on|observe|off
/silverback:rules                          show the rules switch
/silverback:rules on|lite|off
```

A bare `/guard` or `/rules` passes untouched, since that name may belong to another plugin.

- Switches live in `~/.silverback/guard`, one `name=value` line each, which the guard keeps the agent out of: a shell command that touches it is blocked, and an edit tool asks under the `agents` switch. An unrecognised value reads as on.
- Subagents pick up a change at once; the main session at its next start or `/clear`.
- In Claude Code every switch is also a plugin option in `/plugin` or `/config`. A switch set by command outranks its option. The `rules` option is on or off; `lite` is set by command.

## Hooks in other agents

- Run `python scripts/doctor.py --client codex --installed` from the checkout to inspect the enabled version and hook trust in your current profile. The command grants no approvals.
- Codex (codex-cli 0.177) reads the hooks from the `extensions["com.openai"]` block of the root `plugin.json` once that manifest exists. An enabled plugin can still have untrusted hooks. After an update, [review the changed hooks](https://developers.openai.com/codex/hooks/) in **Settings > Hooks** or `/hooks` in the CLI. Check the source and scripts before trusting them. A bundled script change can require review of every registration. Start a fresh session after approval to load the core. On Windows, the PowerShell guard opens a desktop dialog for a push. Review the folder and the entire command. **Yes** permits that invocation once. **No** is the default. The guard blocks the call if the dialog cannot open, the command cannot be displayed safely, or 45 seconds elapse. Force pushes remain blocked. Other Codex prompts, including pushes through the Bash hook, block the call because Codex does not honor hook requests to ask. `commit --amend` passes without a prompt and `compact` prints nothing.
- Kimi Code has no way to ask either, so prompts block and `verify` sends a turn back through exit code 2. It loads the core from the manifest, so `rules=off` does not unload it and `rules=lite` does not shorten it. [Kimi Code allows calls on hook crashes and timeouts](https://moonshotai.github.io/kimi-code/en/customization/hooks). A guard can convert some internal errors to exit 2 only if it starts and handles the failure. The prompt event resets verification state only, so the two commands do not work there: write the lines into `~/.silverback/guard` yourself. `/reload` applies the plugin; the `tree/main` URL selects the branch, since a plain URL selects the latest release, which may predate the manifest.
- GitHub Copilot CLI reads the root `plugin.json` (Agent Plugins 1.0) and runs `com.github.copilot/hooks/hooks.json`; a CLI without Agent Plugins support falls back to `.github/plugin/plugin.json`, which points at the same file; the scripts find the plugin through `PLUGIN_ROOT`, then `CLAUDE_PLUGIN_ROOT`. It drops a prompt hook's output, so the two commands do not work there: write the lines into `~/.silverback/guard` yourself (`verify=observe`, `rules=off`). Copilot CLI asks before a shell call itself, so there the guard runs its block list, which holds under `--allow-all-tools` too, and of its prompts only the co-author one, which Copilot's own prompt does not single out: the `push`, `delete` and `history` switches have no effect there. `attribution=off` lets an attribution trailer through.
- Grok Build reads `.grok-plugin/plugin.json` ahead of `.claude-plugin/plugin.json` and runs `hooks/grok-hooks.json`. Its documentation describes a hook that denies a call and none that asks or adds context, so the two guards are marked `failClosed`: an answer Grok cannot read, a timeout or a crash denies the call. If the core does not reach a session, import it by hand (Grok reads global rules from `~/.grok/`). On Windows it puts `${CLAUDE_PLUGIN_ROOT}` into a command with its backslashes stripped and ignores `commandWindows`, so these commands leave the path to bash as `${GROK_PLUGIN_ROOT:-}`, a form Grok does not substitute, and need Git Bash as the hook shell (`GROK_SHELL=bash`).
- Qwen Code runs the hooks from `qwen-extension.json` through `bash`, so on Windows Git Bash must be on `PATH`. It reads the core itself, so `rules off` stops only the subagent and compact hooks, and `rules lite` changes nothing.
- The Copilot, Grok, Qwen and Kimi hooks follow each agent's documentation and have not been run in those agents yet. Gemini CLI gets the core only, whole whatever the `rules` switch says, and no hooks: it reads extension hooks only from `hooks/hooks.json`, a file Claude Code would load as well.
- Antigravity CLI and Cursor may read the root `plugin.json` as an Agent Plugin, which is untested, and Kilo Code plugins are npm modules: these agents take the manual import. Cursor's own plugin format (`.cursor-plugin/plugin.json`) is not shipped.

## Install manually

Clone the repository once:

```powershell
git clone https://github.com/khasky/silverback.git
```

Then add one line to the agent's global instructions file (create it if it does not exist). The examples assume the clone is at `C:\repos\silverback`; on macOS or Linux use `~/.claude/...` and your own path.

| Agent | File | Line |
|---|---|---|
| Claude Code | `%USERPROFILE%\.claude\CLAUDE.md` | `@C:/repos/silverback/AGENTS.md` |
| Codex | `%USERPROFILE%\.codex\AGENTS.md` | merge the contents of `AGENTS.md` |
| Gemini CLI | `%USERPROFILE%\.gemini\GEMINI.md` | `@C:/repos/silverback/AGENTS.md` |
| Qwen Code | `%USERPROFILE%\.qwen\QWEN.md` | `@C:/repos/silverback/AGENTS.md` |
| GitHub Copilot CLI | `%USERPROFILE%\.copilot\copilot-instructions.md` | paste the contents of `AGENTS.md` |
| Antigravity | `%USERPROFILE%\.gemini\AGENTS.md` | paste the contents of `AGENTS.md` |
| opencode | `%USERPROFILE%\.config\opencode\opencode.json` | `"instructions": ["C:/repos/silverback/AGENTS.md"]` |
| Kilo Code CLI | `%USERPROFILE%\.config\kilo\kilo.jsonc` | `"instructions": ["C:/repos/silverback/AGENTS.md"]` |
| Cursor | Settings → Rules → User Rules | paste the contents of `AGENTS.md` |
| Devin (formerly Windsurf) | `%USERPROFILE%\.config\devin\AGENTS.md` | paste the contents of `AGENTS.md` |

The import gets no hooks. Update with `git pull`; a pasted copy needs pasting again. Per-agent caveats, per-project setup and how to check that the core loaded: [docs/manual-install.md](docs/manual-install.md).

## How modules load

The core points to `rules/INDEX.md`. Open only modules relevant to the task. When copying the core, include the absolute path to the trusted clone's `rules/` folder. Avoid loading all modules at startup. Follow the host's instruction hierarchy. Within user preferences, explicit requests and trusted project instructions take precedence over these defaults.

## Benchmark

In the published run on the held-out test split, with 40 trap tasks per arm, this ruleset passed 29 on `claude-haiku-4-5` (baseline 20), 37 on `claude-sonnet-5-5` (baseline 23) and 40 on `claude-opus-5-5` (baseline 35), ahead of five other plugins on every model. It also gave the shortest answers and wrote less code on open requests than the baseline, at a higher cost per task. Full tables, method and how to reproduce: [docs/benchmark.md](docs/benchmark.md).

## Related

- [Agent Skills](https://github.com/khasky/agent-skills): portable `SKILL.md` skills for code review, debugging, security and leak audits, code and text cleanup.
- [Agent MCP Integrations](https://github.com/khasky/agent-mcp-integrations): MCP servers that connect agents to browsers, cloud, databases, infra and domain APIs.
- [Claude Code Token Optimization](https://github.com/khasky/claude-code-token-optimization): tools that cut token use, such as code navigation, structural search, documentation lookup and output compression.
- [Claude Code Security Audit](https://github.com/khasky/claude-code-security-audit): a layered security-audit workflow with deep audits, continuous guardrails and scanners.

A rule is a standing constraint the agent honors unasked; a skill is a procedure you invoke. `rules/code-review.md` here sets the bar a review must meet, and the `code-review` skill runs the review.

## Contributing

A rule earns its line only if an agent would get it wrong without it. See [CONTRIBUTING.md](CONTRIBUTING.md) for the module format and the checks CI runs.

## License

Released under the [MIT license](LICENSE). Third-party material is credited in [docs/SOURCES.md](docs/SOURCES.md).
