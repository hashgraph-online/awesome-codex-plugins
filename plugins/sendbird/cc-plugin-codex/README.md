<p align="center">
  <img src="assets/cc-plugin-codex-logo.svg" height="128" alt="cc-plugin-codex" />
</p>

<h3 align="center">Claude Code Plugin for Codex</h3>

<p align="center">
  Run Claude Code reviews, rescue tasks, session transfer, and tracked background work from inside Codex.
</p>

<p align="center">
  <a href="#quick-start"><strong>Quick Start</strong></a> ·
  <a href="#commands"><strong>Commands</strong></a> ·
  <a href="#background-jobs"><strong>Background Jobs</strong></a> ·
  <a href="#review-gate"><strong>Review Gate</strong></a> ·
  <a href="#how-this-differs-from-upstream"><strong>vs Upstream</strong></a> ·
  <a href="https://github.com/sendbird/cc-plugin-codex/issues"><strong>Issues</strong></a> ·
  <a href="https://hol.org/registry/plugins/sendbird%2Fcc-plugin-codex"><strong>HOL Registry</strong></a>
</p>

---

## What Is This?

`cc-plugin-codex` turns Codex into a host for Claude Code work. **Codex stays in charge of the thread. Claude Code does the review and rescue work.** `$cc:transfer` is the other direction: it saves the current Codex thread as a Claude Code session you can resume.

It adds eight commands: `$cc:review`, `$cc:adversarial-review`, `$cc:rescue`, `$cc:transfer`, `$cc:status`, `$cc:result`, `$cc:cancel`, and `$cc:setup`. Background work runs in Codex subagents and is tracked as jobs you can inspect, open, and cancel. An optional turn-end review gate is included.

It follows the shape of [openai/codex-plugin-cc](https://github.com/openai/codex-plugin-cc), in the opposite direction.

## Quick Start

**Prerequisites:** Node.js 18+, Codex with plugin hooks, and the `claude` CLI installed and signed in (`npm install -g @anthropic-ai/claude-code && claude auth login`). Branch reviews, the review gate, and a review or rescue whose checkout changes project config need Claude Code 2.1.281 or later.

1. Install:

   ```bash
   codex plugin marketplace add sendbird/codex-marketplace
   codex plugin add cc@sendbird
   ```

   Or use the helper, which does the same and also enables the Codex hook feature gate and trusts the plugin's hooks:

   ```bash
   npx cc-plugin-codex install
   ```

2. Open Codex and run `$cc:setup`. It checks Claude Code, enables `[features].hooks`, trusts this plugin's hooks, and adds the plugin's data directory to the sandbox writable roots. If it adds writable roots, restart Codex and run it again.

3. Try it:

   ```text
   $cc:review --background
   $cc:status
   $cc:result
   ```

On Windows, use the marketplace or `npx` path. Codex treats native Windows as experimental and recommends WSL.

## Commands

| Command | What it does |
| --- | --- |
| `$cc:review` | Read-only Claude Code review of your changes |
| `$cc:adversarial-review` | Review that challenges the approach, tradeoffs, and hidden assumptions |
| `$cc:rescue` | Hand a task to Claude Code: bugs, fixes, investigations, follow-ups |
| `$cc:transfer` | Create a resumable Claude Code session from the current Codex thread |
| `$cc:status` | List running and recent jobs, or inspect one |
| `$cc:result` | Open the output of a finished job |
| `$cc:cancel` | Cancel an active background job, or retry one left in `cancel_failed` |
| `$cc:setup` | Verify install, auth, and hooks; toggle the review gate |

Use `$cc:review` for a plain correctness review, `$cc:adversarial-review` for risky config, migration, or design changes, `$cc:rescue` when Claude should investigate or change code, and `$cc:transfer` when you want to continue this Codex thread in Claude Code.

### `$cc:review`

```text
$cc:review                              # uncommitted changes
$cc:review --base main                  # branch vs main
$cc:review --background                 # run as a tracked background job
$cc:review --model sonnet --effort high
```

**Flags:** `--base <ref>`, `--scope <auto|working-tree|branch>`, `--wait`, `--background`, `--model <model>`, `--effort <low|medium|high|xhigh|max>`

`--scope auto` (default) picks working-tree or branch from `git status`. `--base` cannot be combined with `--scope working-tree`. A diff too large to inline falls back to a summary, and Claude reads the diff with read-only `git diff`.

### `$cc:adversarial-review`

Same flags as `$cc:review`. Text after the flags steers the focus:

```text
$cc:adversarial-review --background question the retry and rollback strategy
```

### `$cc:rescue`

```text
$cc:rescue investigate why the tests started failing
$cc:rescue --resume apply the top fix from the last run
$cc:rescue --background investigate the regression
```

| Flag | Description |
| --- | --- |
| `--background` / `--wait` | Run as a background job, or in the foreground |
| `--resume` (`--resume-last`) | Continue the most recent Claude Code task |
| `--fresh` | Start a new task |
| `--write` | Allow file edits (default) |
| `--model <model>`, `--effort <level>` | See [Models and effort](#models-and-effort) |
| `--prompt-file <path>` | Read the task from a file |

Without `--resume` or `--fresh`, rescue asks once whether to continue a resumable Claude session. Phrasing like "continue the last run" or "start over" guides the choice.

### `$cc:transfer`

Creates a Claude Code session from the current Codex thread and prints `cd <cwd> && claude --resume <uuid>`. It does not open Claude and it does not create a background job.

The companion reads the thread with `thread/read`, writes a markdown handoff under the plugin data directory at `transfers/<thread-id>-<timestamp>.md`, and makes one short `claude -p` call. That call's user message is the handoff, including an instruction to acknowledge it and wait. Tools are off, so the seed cannot act. The handoff keeps the newest turns that fit and says how many earlier turns were omitted. Tool calls are one line each.

```text
$cc:transfer
$cc:transfer --thread <id>
$cc:transfer --model sonnet --effort low
```

**Flags:** `--thread <id>`, `--model <model>`, `--effort <low|medium|high|xhigh|max>`

`--thread` overrides `CODEX_THREAD_ID`. Pass it when that variable is missing.

### `$cc:status`, `$cc:result`, `$cc:cancel`

```text
$cc:status                  # jobs owned by this Codex session
$cc:status --all            # every job in this repository
$cc:status --wait <job-id>  # block until the job finishes
$cc:result [<job-id>]       # latest finished job, or a specific one
$cc:cancel <job-id>
```

A result shows the **Claude Code session** id; reopen it with `claude --resume <session-id>`. The **Owning Codex session** only says which Codex thread owns the job.

`$cc:cancel` signals the job's Claude process, so it runs with escalated sandbox permissions. A job left in `cancel_failed` is still cancellable: run `$cc:cancel` again, with its id, or with no id when it is the only cancellable job. If the process is already gone, the job is recorded as cancelled.

### `$cc:setup`

```text
$cc:setup
$cc:setup --enable-review-gate
$cc:setup --disable-review-gate
```

Setup is also the repair path: rerun it after any plugin update applied outside `npx cc-plugin-codex update`. Codex marks hooks as modified whenever plugin files change, and leaves them off until they are trusted again.

### Models and effort

The model defaults to `CC_PLUGIN_CODEX_DEFAULT_MODEL`, then `opus`. Effort defaults to `CC_PLUGIN_CODEX_DEFAULT_EFFORT`; when that is unset or blank, no `--effort` is sent and Claude Code owns the effort default. Explicit `--model` and `--effort` always win.

The friendly aliases `fable`, `opus`, `sonnet`, and `haiku` are matched case-insensitively and canonicalized to lowercase; every other `--model` value passes through unchanged, including full model IDs and provider-specific names. Run `/model` in Claude Code to see which models and effort levels your account supports. Effort must be `low`, `medium`, `high`, `xhigh`, or `max` (`none` and `minimal` mean `low`).

Set defaults in `~/.codex/config.toml` and restart Codex:

```toml
[shell_environment_policy.set]
CC_PLUGIN_CODEX_DEFAULT_MODEL = "sonnet"
CC_PLUGIN_CODEX_DEFAULT_EFFORT = "high"
```

That table reaches review, adversarial review, rescue, and transfer, but not the review gate, which is a hook. For the gate, export the same variables in the shell that launches Codex.

### Project settings and untrusted branches

`claude -p` trusts its working directory, so a checkout's project hooks, `env`, and `.mcp.json` servers would otherwise run without a prompt. The plugin limits that:

- **Branch reviews** run in a worktree of the reviewed commit with `--setting-sources user`. That commit's hooks, `env`, `.claude/rules`, `CLAUDE.md`, and `AGENTS.md` do not load, and its deny rules do not apply. User settings, managed settings, and the review's own `--settings` file still load.
- **The review gate** always uses `--setting-sources user`.
- **Working-tree reviews, rescue, and transfer** use `--setting-sources user` only when project config differs from `merge-base(HEAD, <default branch>)`. Project config is `.claude/**`, `.mcp.json`, `CLAUDE.md`, `CLAUDE.local.md`, and `AGENTS.md` at any depth, including staged, unstaged, and untracked files. The command names the changed paths. A checkout with no history shared with the default branch is also isolated. If no default branch is found, or git is missing, project settings load normally.

Each isolated run needs Claude Code 2.1.281 or later and refuses older versions. Provider and auth settings that live only in project settings (`env.ANTHROPIC_BASE_URL`, `env.CLAUDE_CODE_USE_BEDROCK`, `apiKeyHelper`) are invisible to an isolated run; put them in user settings or the environment.

Known limits:

- A trusted base-settings hook that runs a script the branch modified (for example `npm run lint`) still runs that script.
- A malicious default branch is not covered.
- A long-lived branch whose `CLAUDE.md` differs from the default branch is always isolated.
- `@path` imports in an unchanged `CLAUDE.md` are not followed, so editing the imported file does not isolate the run.
- Untracked nested git repositories are not searched, except one named `.claude`.
- A tracked project-config symlink pointing outside the repository is not followed.

## Background Jobs

Every review and rescue command accepts `--background`. The parent Codex thread keeps going while a Codex subagent runs the Claude command and records it as a job.

- **Ownership.** Jobs belong to the user-facing Codex session, even when a subagent does the work, so plain `$cc:status` and `$cc:result` follow your thread.
- **Completion nudge.** When the job finishes, the subagent tries to tell the parent which `$cc:result <job-id>` to open. It is best effort.
- **Unread reminder.** Your next prompt after a finished, unread job reminds you that a result is waiting.
- **Lifecycle.** Session end does not kill running jobs. A job whose owning process has died is marked failed.

```text
$cc:rescue --background investigate the performance regression
# ... keep working ...
$cc:result task-abc123
```

## Review Gate

An optional turn-end hook. When enabled, Claude Code reviews the last Codex response before the turn can finish. `ALLOW:` lets the turn finish. `BLOCK:` sends the feedback back to Codex.

- **Off by default.** Enable with `$cc:setup --enable-review-gate`.
- **Model and effort.** The gate passes `--model` and `--effort` from `CC_PLUGIN_CODEX_DEFAULT_MODEL` and `CC_PLUGIN_CODEX_DEFAULT_EFFORT` in the environment that launched Codex. With neither set, it adds neither flag.
- **Token cost.** It can run after every turn that edits files. It skips turns with no net edits.
- **Failures block.** A failed, empty, or unexpected review blocks the turn and points you to `$cc:review --wait`. Codex gives the hook 15 minutes.
- **Skips without blocking** when Claude Code is older than 2.1.281, `git` is missing, the turn's changes cannot be delimited, the effort variable is invalid, or Claude is not signed in under user settings.
- **Not in subagents.** Child sessions skip the gate and unread reminders.

Only enable it when you are watching the session.

## How This Differs From Upstream

| | [openai/codex-plugin-cc](https://github.com/openai/codex-plugin-cc) | This repository |
| --- | --- | --- |
| **Host** | Claude Code | Codex |
| **Commands** | `/codex:review`, `/codex:rescue`, … | `$cc:review`, `$cc:rescue`, … |
| **Runtime** | Codex app-server and broker | A fresh `claude -p` per invocation |
| **Review gate** | Reviews the previous Claude response | Reviews the previous Codex response |
| **Model flags** | Codex models and effort | Claude models and effort |

## Install, Update, Uninstall

```bash
npx cc-plugin-codex install     # add the marketplace, install, enable hooks
npx cc-plugin-codex update      # refresh the marketplace, reinstall, re-trust hooks
npx cc-plugin-codex uninstall
```

All three are safe to re-run. There is also a POSIX-only script that runs the same installer from the `main` branch:

```bash
curl -fsSL "https://raw.githubusercontent.com/sendbird/cc-plugin-codex/main/scripts/install.sh" | bash
```

After installing or updating any other way, run `$cc:setup`.

## Authentication

This plugin does not offer Claude.ai login, and it does not collect, store, or intermediate Claude.ai credentials or session tokens. It runs the `claude` CLI installed for the current user, which signs in through `claude auth login`.

When `ANTHROPIC_API_KEY` is set, setup and the review gate treat the CLI as signed in. Only a non-empty value is checked. The key is never written to logs, files, or arguments. The spawned CLI inherits the current process environment.

## Troubleshooting

- **Claude Code not found.** `npm install -g @anthropic-ai/claude-code && claude auth login`, then `$cc:setup`.
- **Commands not recognized.** Reinstall and restart Codex.
- **Hooks not firing.** Run `$cc:setup`. It enables `[features].hooks` and re-trusts the hooks. Restart Codex if it changed the feature flag.
- **No completion nudge.** Use `$cc:status` and `$cc:result`. If the job may belong to an older session in this repository, use `$cc:status --all`.
- **Large diff.** Narrow the review with `--base` or `--scope working-tree`.
- **Review gate using too many tokens.** `$cc:setup --disable-review-gate`.

## License

[Apache-2.0](LICENSE). See [NOTICE](NOTICE) for attribution.
