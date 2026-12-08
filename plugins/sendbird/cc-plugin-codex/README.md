<p align="center">
  <img src="assets/cc-plugin-codex-logo.svg" height="128" alt="cc-plugin-codex" />
</p>

<h3 align="center">Claude Code Plugin for Codex</h3>

<p align="center">
  Run Claude Code reviews, rescue tasks, and tracked background work from inside Codex.
</p>

<p align="center">
  <code>cc-plugin-codex</code> runs inside Codex and lets you use Claude Code and Claude models for review, rescue, and tracked background workflows.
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

`cc-plugin-codex` turns Codex into a host for Claude Code work.
**Codex stays in charge of the thread. Claude Code does the review and rescue work.**

You get seven commands (`$cc:review`, `$cc:adversarial-review`, `$cc:rescue`, `$cc:status`, `$cc:result`, `$cc:cancel`, `$cc:setup`) that launch tracked Claude Code work, manage lifecycle and ownership, and surface results back into Codex.

That includes:
- Built-in Codex subagent orchestration for rescue and background review flows
- Session-scoped tracked jobs with status, result, and cancel commands
- Background completion nudges that steer you to the right `$cc:result <job-id>`
- An optional turn-end review gate
- GitHub CI coverage on Windows, macOS, and Linux

It follows the shape of [openai/codex-plugin-cc](https://github.com/openai/codex-plugin-cc) but runs in the opposite direction.

## Quick Start

### 1. Install

Install from the Sendbird marketplace:

```bash
codex plugin marketplace add sendbird/codex-marketplace
codex plugin add cc@sendbird
```

Then install `cc` from the Sendbird marketplace inside Codex, and run `$cc:setup` once.

`cc-plugin-codex` uses Codex native plugin hooks. The active plugin copy lives under Codex's plugin cache. On macOS and Linux the hook `command` resolves `$PLUGIN_ROOT`. On Windows, Codex does not expand that token, so each hook's `commandWindows` loads the same script from `process.env.PLUGIN_ROOT`. There is no separate local checkout install.

The optional `npx` helper runs the same marketplace/cache install path and enables the required Codex feature gates:

```bash
npx cc-plugin-codex install
```

On Windows, prefer the Sendbird marketplace path or the `npx` helper. The shell-script helper below is POSIX-only.
Codex CLI's official guidance still treats Windows support as experimental and recommends a WSL workspace for the best Codex experience. Claude Code supports both native Windows and WSL.

> **Prerequisites:** Node.js 18+, Codex with hook support, and `claude` CLI installed and authenticated. Branch reviews, the turn-end review gate, and a review or rescue whose checkout changes project config need Claude Code 2.1.281 or later.
> If you don't have the Claude CLI yet:
> ```bash
> npm install -g @anthropic-ai/claude-code && claude auth login
> ```

### 2. Verify

Open Codex and run:

```text
$cc:setup
```

All checks should pass. If any fail, `$cc:setup` tells you what to fix.
If setup adds the marketplace-qualified plugin-data root and legacy migration roots to the writable-root list, restart Codex and rerun the same command; a requested review-gate toggle waits for that restart.

### 3. Try It

```text
$cc:review --background
```

That launches a Claude Code review from a Codex-managed background flow. You can check on it immediately:

```text
$cc:status
$cc:result
```

When it finishes, Codex should nudge you toward the right result. If not, `$cc:status` and `$cc:result` are always the fallback.

## Commands

| Command | What It Does |
| --- | --- |
| `$cc:review` | Read-only Claude Code review of your changes |
| `$cc:adversarial-review` | Design-challenging review — questions approach, tradeoffs, hidden assumptions |
| `$cc:rescue` | Hand a task to Claude Code — bugs, fixes, investigations, follow-ups |
| `$cc:status` | List running and recent Claude Code jobs, or inspect one job |
| `$cc:result` | Open the output of a finished job |
| `$cc:cancel` | Cancel an active background job, or retry one left in `cancel_failed` |
| `$cc:setup` | Verify installation, auth, hooks, and review gate |

Quick routing rule:
- Use `$cc:review` for straightforward correctness review of the current diff.
- Use `$cc:adversarial-review` for riskier config/template/migration/design changes, or whenever you want stronger challenge on assumptions and tradeoffs.
- Use `$cc:rescue` when you want Claude Code to investigate, validate by changing code, or actually fix/implement something.

### `$cc:review`

Standard read-only review of your current work.

```text
$cc:review                          # review uncommitted changes (default: opus)
$cc:review --base main              # review branch vs main
$cc:review --scope branch           # explicitly compare branch tip to base
$cc:review --background             # run in background, check with $cc:status later
$cc:review --model sonnet           # switch to sonnet
$cc:review --model fable            # use Fable
$cc:review --model opus --effort xhigh  # explicitly raise opus effort
```

**Flags:** `--base <ref>`, `--scope <auto|working-tree|branch>`, `--wait`, `--background`, `--model <model>`, `--effort <low|medium|high|xhigh|max>`

**Defaults:** explicit `--model` takes precedence over `CC_PLUGIN_CODEX_DEFAULT_MODEL`, which falls back to `opus` when unset or blank. Explicit `--effort` takes precedence over `CC_PLUGIN_CODEX_DEFAULT_EFFORT`; when that variable is unset or blank, no `--effort` is sent, so each model keeps whatever effort Claude Code defaults to. An invalid effort value is rejected with the same error as an invalid `--effort` flag. After trimming surrounding whitespace, the friendly aliases `fable`, `opus`, `sonnet`, and `haiku` are matched case-insensitively and canonicalized to lowercase; every other `--model` value passes through unchanged for Claude Code to resolve, including full model IDs and provider-specific names. Claude Code owns which effort levels each model supports, so check `/model` rather than assuming a level applies everywhere.

To choose defaults for review, adversarial review, and rescue, add the variables to the existing `[shell_environment_policy.set]` table in `~/.codex/config.toml` (or create the table if absent):

```toml
[shell_environment_policy.set]
CC_PLUGIN_CODEX_DEFAULT_MODEL = "sonnet"
CC_PLUGIN_CODEX_DEFAULT_EFFORT = "high"
```

Restart Codex to load the setting. The model may be any alias, full model ID, or provider-specific name accepted by your Claude Code CLI; surrounding whitespace is trimmed. Effort must be `low`, `medium`, `high`, `xhigh`, or `max` (`none` and `minimal` are accepted as `low`). Explicit `--model` and `--effort` still override these.

`[shell_environment_policy.set]` applies to Codex shell commands, which is how `$cc:review`, `$cc:adversarial-review`, and `$cc:rescue` run. It does not reach the turn-end review gate. That gate is a Codex hook, and Codex starts hooks with the environment of the Codex process itself, not with the shell-policy table. To use the same defaults for the gate, export `CC_PLUGIN_CODEX_DEFAULT_MODEL` and `CC_PLUGIN_CODEX_DEFAULT_EFFORT` in the environment that launches Codex, then start a new Codex session. With neither variable set there, the gate adds neither `--model` nor `--effort`.

**Model discovery:** run `/model` in Claude Code to see the models and effort levels available to your current account and provider, then pass the selected alias or full ID to this plugin. The plugin intentionally does not maintain a static model catalog, a per-model effort table, or force `[1m]`; Claude Code owns alias versions, supported effort levels, managed restrictions, provider routing, and extended-context eligibility.

Scope `auto` (the default) inspects `git status` and chooses between working-tree and branch automatically.

### Project settings and untrusted branches

`claude -p` treats the working directory as trusted, so a checkout's hooks, `env`, and `.mcp.json` servers would otherwise run without a prompt.

A branch review runs in a worktree of the commit under review and always passes `--setting-sources user`. It does not load that commit's hooks, `env`, `.claude/rules`, `CLAUDE.md`, or `AGENTS.md`. Project deny rules do not apply there. User settings, managed settings, and the review's own `--settings` file still do. Branch reviews need Claude Code 2.1.281 or later.

The turn-end review gate always passes `--setting-sources user`. A checkout alone can fire it. If Claude Code is older than 2.1.281, or `claude --version` cannot be read as a release version, the gate skips before the auth probe and does not block the turn. If `git` is not installed, the gate skips and does not block the turn. If the turn's working tree cannot be delimited, the gate skips that turn and does not block it. An old CLI is not reported as signed out. An invalid `CC_PLUGIN_CODEX_DEFAULT_EFFORT` also skips with a note and does not block the turn. The gate's auth probe is `claude --setting-sources user auth status` (on Claude Code 2.1.339, `--setting-sources` is accepted only before the subcommand). Provider and auth settings that exist only in project or local settings, such as `env.CLAUDE_CODE_USE_BEDROCK`, `env.ANTHROPIC_BASE_URL`, or `apiKeyHelper`, are not visible to that probe or to a run that passes `--setting-sources user`. Put them in user settings or the process environment. Otherwise the gate skips instead of blocking every turn.

A working-tree review, an adversarial working-tree review, and rescue (including the default `--write` mode) pass `--setting-sources user` only when project config differs from `merge-base(HEAD, <default branch>)`. The compared files are `.claude/**`, `.mcp.json`, and `CLAUDE.md`, `CLAUDE.local.md`, or `AGENTS.md`, at any depth. Names match case-insensitively, and a `.claude` path counts even when it is the whole entry, such as a symlink to another directory. The comparison includes staged changes, unstaged changes, and untracked files that are not ignored, and it uses the repository toplevel even when the command starts in a subdirectory. A clean checkout of another branch is included, because it differs from that merge-base. A branch that is only behind the default branch is not. A checkout that shares no history with the default branch is isolated. That is merge-base exit 1 only. A missing local branch name is resolved as `origin/<name>` before the comparison, including a name that contains a slash, such as `release/main`. A dangling `origin/HEAD` falls through to `main`, `master`, or `trunk`. A checkout with no commits yet is compared to the empty tree, so any project config there is isolated. An untracked directory entry is matched after its trailing slash is removed, so an untracked `.claude/` repository is isolated. A tracked project-config symlink counts when a changed path is that symlink's target inside the repository. The comparison is case-insensitive. The symlink does not isolate the review by itself. The command prints one line naming the changed paths, capped at a few, or naming that missing history. Claude Code older than 2.1.281 is refused in that case, and the changed settings are not loaded. If no default branch can be detected, or git is not installed, project settings load as they do today.

Known limits:

- A hook in the trusted base settings that runs a script the branch modified (for example `npm run lint`) still runs that script.
- A malicious default branch is not covered.
- A long-lived branch whose `CLAUDE.md` differs from the default branch gets isolated.
- An unchanged `CLAUDE.md` can `@path`-import a file the change edits. Those imports are not resolved, so that edit does not isolate the review.
- An untracked nested git repository under any other directory name, such as `sub/`, is not searched. `sub/CLAUDE.md` inside it is not seen.
- A tracked project-config symlink that points outside the repository is not followed. An edit to that outside target does not isolate the review.

In foreground, review returns the result directly. In background, the plugin uses a Codex built-in subagent, tracks the review as a job, and nudges you to open the result when it completes.

If the diff is too large to inline safely, the review prompt falls back to concise status/stat context and tells Claude to inspect the diff directly with read-only `git diff` commands instead of failing the run.

### `$cc:adversarial-review`

Same as `$cc:review`, but steers Claude to challenge the implementation — tradeoffs, alternative approaches, hidden assumptions.

```text
$cc:adversarial-review
$cc:adversarial-review --background question the retry and rollback strategy
$cc:adversarial-review --base main challenge the caching design
```

Accepts the same flags as `$cc:review`, plus free-text focus after flags to steer the review.

Background adversarial review uses the same tracked built-in subagent pattern as `$cc:review`.

### `$cc:rescue`

Hand a task to Claude Code. This is the main way to delegate real work — bug fixes, investigations, refactors.

```text
$cc:rescue investigate why the tests started failing
$cc:rescue fix the failing test with the smallest safe patch
$cc:rescue --resume apply the top fix from the last run
$cc:rescue --background investigate the regression
$cc:rescue --model sonnet --effort medium investigate the flaky test
```

**Flags:**

| Flag | Description |
| --- | --- |
| `--background` | Run in background; check later with `$cc:status` |
| `--wait` | Run in foreground |
| `--resume` | Continue the most recent Claude Code task |
| `--resume-last` | Alias for `--resume` |
| `--fresh` | Force a new task (don't resume) |
| `--write` | Allow file edits (default) |
| `--model <model>` | Any Claude Code model alias, full model ID, or provider-specific name; defaults to `CC_PLUGIN_CODEX_DEFAULT_MODEL`, then `opus`. Run `/model` in Claude Code to discover options available to your account and provider. |
| `--effort <level>` | Reasoning effort: `low`, `medium`, `high`, `xhigh`, `max`. Explicit `--effort` wins over `CC_PLUGIN_CODEX_DEFAULT_EFFORT`. Unset and blank leave Claude Code's own effort default. Claude Code owns which levels each model supports. |
| `--prompt-file <path>` | Read task description from a file |

**Resume behavior:** If you don't pass `--resume` or `--fresh`, rescue checks for a resumable Claude session and asks once whether to continue or start fresh. Your phrasing guides the recommendation — "continue the last run" → resume, "start over" → fresh.

Background rescue runs through a built-in Codex subagent. When the child finishes, the plugin tries to nudge the parent thread with the exact `$cc:result <job-id>` to open.

### `$cc:status`

```text
$cc:status                          # list active and recent jobs
$cc:status task-abc123              # detailed status for one job
$cc:status --all                    # show all tracked jobs in this repository workspace
$cc:status --wait task-abc123       # block until job completes
```

By default, `$cc:status` shows jobs owned by the current Codex session. Use `--all` when you want the wider repository view across older or sibling sessions in the same workspace.

### `$cc:result`

```text
$cc:result                          # open the latest finished job for this session/repo
$cc:result task-abc123              # show finished job output
```

When a job came from a built-in background child, the output can show both:
- the **Claude Code session** you can resume with `claude --resume ...`
- the **Owning Codex session** that owns the tracked job inside Codex

To reopen the Claude Code session directly:

```bash
claude --resume <session-id>
```

### `$cc:cancel`

```text
$cc:cancel task-abc123              # cancel a running job
```

`$cc:cancel` signals the Claude process for that job. Run the companion command with escalated sandbox permissions, and do not try it first in the default sandbox. A job left in `cancel_failed` is still cancellable: run `$cc:cancel` again, with the job id or with no id when it is the only cancellable job. If the process is already gone, the retry records the job as cancelled.

### `$cc:setup`

```text
$cc:setup                           # verify everything
$cc:setup --enable-review-gate      # turn on turn-end review gate
$cc:setup --disable-review-gate     # turn it off
```

Setup checks Claude Code availability, native plugin hook feature gates, and review-gate state. If Claude Code isn't installed, it offers to install it.
This is also the repair path for marketplace-installed copies of the plugin: `$cc:setup` confirms `[features].hooks = true`, trusts this plugin's current native hook hashes, and allows sandboxed writes to Codex's injected marketplace-qualified plugin-data root plus the legacy roots needed for one-time migration. If those writable roots were just added, restart Codex and rerun setup before changing the review gate.

## Background Jobs

All review and rescue commands support `--background`. Background jobs are tracked per-session with full lifecycle management:

1. **Queued → Running → Completed** — jobs progress through states automatically.
2. **Built-in subagent background flows** — background rescue, review, and adversarial review use Codex-managed subagent turns rather than stuffing `--background` into the companion command itself.
3. **Completion nudges** — when a background built-in flow finishes, the plugin tries to nudge the parent thread with the right `$cc:result <job-id>`. If that nudge cannot surface cleanly, unread-result hooks are the backstop.
   The nudge is intentionally just a pointer. The actual stored result still opens through `$cc:result`.
4. **Unread-result fallback** — when you submit your next prompt after a finished unread job, Codex can remind you that a result is waiting and point you to `$cc:status` / `$cc:result`.
5. **Session ownership** — jobs stay attached to the user-facing parent Codex session even when a built-in rescue/review child does the actual work, so plain `$cc:status`, `$cc:result`, and resume-candidate detection still follow the parent thread.
6. **Cleanup on exit** — when your Codex session ends, detached jobs keep running. Session end only reaps jobs whose owner is already dead, and stale reserved job markers are cleaned up over time.

**Typical background flow:**

```text
$cc:rescue --background investigate the performance regression
# ... keep working ...
# Codex nudges with the exact result command when possible
$cc:result task-abc123
```

### What “background” means here

- The parent Codex thread does not wait.
- The Claude companion command still runs in the foreground inside its own worker/subagent thread.
- For rescue and background review flows, the plugin prefers Codex built-in subagents and only uses job polling/status commands as the durable backstop.

## Review Gate

The review gate is an **optional turn-end hook**. When enabled, Codex runs a Claude Code review of the last Codex response before the turn is allowed to finish.

- Claude returns `ALLOW:` → the turn finishes normally.
- Claude returns `BLOCK:` → the turn is blocked; Codex continues with the review feedback.

**Caveats:**

- **Disabled by default.** Enable with `$cc:setup --enable-review-gate`.
- **Uses the launch environment.** The gate passes `--model` and `--effort` from `CC_PLUGIN_CODEX_DEFAULT_MODEL` and `CC_PLUGIN_CODEX_DEFAULT_EFFORT` when those variables are set on the Codex process. With neither set, it adds neither flag.
- **Token cost.** Every edit-producing turn can trigger a Claude invocation. This can drain usage limits quickly in active coding sessions.
- **15-minute timeout.** The gate has a hard timeout. If Claude doesn't respond, the turn remains blocked and the error points you to a manual review.
- **Skip-on-no-edits.** The gate computes a working-tree fingerprint baseline and skips review when the last Codex turn made no net edits.
- **Not in nested sessions.** Child sessions (e.g., rescue subagents) suppress the gate to avoid feedback loops.

**Only enable when you're actively monitoring the session.**

## How This Differs From Upstream

| | [openai/codex-plugin-cc](https://github.com/openai/codex-plugin-cc) | This repository |
| --- | --- | --- |
| **Host** | Claude Code hosts the plugin | Codex hosts the plugin |
| **Commands** | `/codex:review`, `/codex:rescue`, … | `$cc:review`, `$cc:rescue`, … |
| **Runtime** | Codex app-server + broker | Fresh `claude -p` subprocess per invocation |
| **Review gate trigger** | End of Claude Code turn | End of Codex turn |
| **Review gate target** | Reviews previous Claude response | Reviews previous Codex response |
| **Model flags** | Codex model names and effort controls | Claude model names and effort values (`low` / `medium` / `high` / `xhigh` / `max`) |

### Where This Goes Further

- **Smart review gate** — fingerprints the working tree and skips turn-end review when the last Codex turn made no net edits, avoiding unnecessary token spend.
- **Nested-session awareness** — suppresses turn-end review and unread-result prompts in child runs, keeping interactive hooks attached to the user-facing thread only.
- **Tracked job ownership** — background jobs track unread/viewed state and session ownership. Session end reaps an owner that is already dead and does not kill a live detached job.
- **Built-in background notify** — rescue and review flows can now wake the parent thread and point directly to `$cc:result <job-id>` instead of relying only on later polling.
- **Unread-result nudges** — completed background jobs are still surfaced in your next prompt as a reliable fallback.
- **Idempotent installer** — installs through Codex's marketplace/cache path and enables native hook feature gates. Safe to re-run for updates.

## Install Variants

### Sendbird marketplace (preferred)

Add the marketplace:

```bash
codex marketplace add sendbird/codex-marketplace
```

Then install `cc` from the Sendbird marketplace inside Codex, and run:

```text
$cc:setup
```

Marketplace/plugin install places the plugin under Codex's plugin cache. `$cc:setup` verifies Claude Code, confirms `[features].hooks = true`, and trusts the current `hooks/hooks.json` hook hashes from the active plugin cache.

### npx helper

```bash
npx cc-plugin-codex install
```

After install, run:

```text
$cc:setup
```

The helper adds the Sendbird marketplace, installs `cc` through Codex app-server, enables native hook feature gates, and removes stale global hook entries from older installs.

### Shell script (POSIX-only)

```bash
curl -fsSL "https://raw.githubusercontent.com/sendbird/cc-plugin-codex/main/scripts/install.sh" | bash
```

After install, run:

```text
$cc:setup
```

### Update

Re-run the marketplace update/install flow or the `npx` helper — both are idempotent. When that marketplace is already configured from the same git source, the helper refreshes it before installing the plugin. A local marketplace source is not refreshed. An update applied by Codex's marketplace UI does not re-trust hooks; `$cc:setup` still does.

```bash
npx cc-plugin-codex update
```

### Uninstall

```bash
npx cc-plugin-codex uninstall
```

## Authentication

This plugin does not offer Claude.ai login, and it does not collect, store, or intermediate Claude.ai credentials or session tokens. It spawns the `claude` CLI installed for the current user. Sign-in is `claude auth login`, which completes through Anthropic's own flow.

When `ANTHROPIC_API_KEY` is already set, setup and the review gate treat the CLI as authenticated. That check only tests that the variable is non-empty. The key is not written to logs, files, or arguments. The spawned CLI inherits the current process environment.

## Troubleshooting

**`$cc:setup` reports Claude Code not found**
```bash
npm install -g @anthropic-ai/claude-code
claude auth login
```

**Commands not recognized in Codex**
Re-run install and restart Codex. This plugin expects Codex plugin support and no longer installs local skill-wrapper fallbacks.

**Hooks not firing**
Check that `hooks = true` is set in `~/.codex/config.toml` under `[features]`. Run `$cc:setup` to verify and auto-repair the feature gate plus this plugin's hook trust hashes, then restart Codex if that flag was just changed.

**A background job finished but I did not get the result nudge**
Use:
```text
$cc:status
$cc:result
```
The built-in notify path is best-effort. The tracked job store and unread hook remain the reliable fallback.

If you think the job may belong to an older session in the same repository, use:
```text
$cc:status --all
```

If a finished result shows both a **Claude Code session** and an **Owning Codex session**, use the Claude Code session for `claude --resume ...`. The owning session is there only to explain which Codex thread owns the tracked job.

**Large review diff caused a failure or was omitted**
That is expected on very large diffs. The plugin now degrades to a compact review context and points Claude toward read-only `git diff` commands instead of trying to inline everything. If you want the full picture, run a narrower review such as:
```text
$cc:review --base main
$cc:review --scope working-tree
```

**Review gate draining tokens**
Disable it: `$cc:setup --disable-review-gate`. The gate can fire after every edit-producing turn, which adds up.

**Background jobs not cleaned up**
Session end does not terminate live jobs. Detached jobs keep running. `$cc:status` reaps a job whose owner is already dead, and `$cc:cancel <job-id>` stops one that is still running.

## License

[Apache-2.0](LICENSE) — see [NOTICE](NOTICE) for attribution.
