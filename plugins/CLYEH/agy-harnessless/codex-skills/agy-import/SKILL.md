---
name: agy-import
description: Hand off the current coding-agent conversation or context (from Claude Code, Codex, Grok Build, Cursor, Windsurf, OpenCode, or any SKILL.md harness) into a fresh Antigravity CLI (agy) conversation and optionally auto-open agy in a new terminal window, after the current agent exits, or in the current terminal. Use when the user asks to transfer/import context into agy, continue the current conversation in Antigravity, or open the current task in agy.
---

# Antigravity Session & Context Import (`$agy-import`)

Transfer your current agent conversation or synthesized task context into a fresh, read-only Antigravity (`agy`) conversation and optionally open `agy` automatically.

## Locating the bridge script

Resolve the bridge command in order:

1. **Bundled plugin / full clone (preferred):** `../../scripts/agy-bridge.mjs` relative to the directory containing this `SKILL.md` → run `node "<BRIDGE>" ...`
2. **Environment override:** if `AGY_BRIDGE_SCRIPT` is set and exists → run `node "$AGY_BRIDGE_SCRIPT" ...`
3. **Global CLI on `PATH`:** if `agy-bridge` is on `PATH` (installed via `npm install -g git+https://github.com/CLYEH/agy-harnessless.git` or `npm link`) → run `agy-bridge ...`

## How to run `import`

Pick the best source mode for the current harness:

- **Codex (auto-discovers latest workspace session under `~/.codex/sessions`):**
  ```bash
  node "<BRIDGE>" import --from codex [--include-tools] [--open new-window|after-exit|current]
  ```
- **Grok Build (auto-discovers latest `chat_history.jsonl` under `~/.grok/sessions`):**
  ```bash
  node "<BRIDGE>" import --from grok [--include-tools] [--open new-window|after-exit|current]
  ```
- **Claude Code (auto-reads active hook transcript or latest workspace JSONL):**
  ```bash
  node "<BRIDGE>" import --from claude [--include-tools] [--open new-window|after-exit|current]
  ```
- **Cursor / Windsurf / OpenCode / Cline / any other harness (inline context or workspace Markdown file):**
  Summarize the current conversation (goal, decisions, modified files, open questions, next step) and pass it via `--context` (or `--source <file-in-workspace>` or stdin):
  ```bash
  node "<BRIDGE>" import --from cursor --context "<concise handoff summary>" [--open new-window|after-exit|current]
  ```

## Tool history (`--include-tools`)

- Off by default (keeps digests compact with `[tool: <name>]` markers only).
- Pass `--include-tools` when the user wants compact tool call arguments and bounded tool results included in the transferred context.

## Auto-open modes (`--open`)

- `none` (default): prints the Antigravity conversation ID and `agy --conversation <id>` without spawning any window.
- `new-window` (aliases: `window`, `new`, `terminal`): opens a new interactive terminal window immediately running `agy --conversation <id>` in the target repo.
- `after-exit` (aliases: `on-exit`, `wait-exit`, `handoff`): schedules a detached watcher that opens `agy --conversation <id>` in a terminal window the moment the host agent process exits. In Codex it waits for the Codex session's thread lock, so agy opens about a minute after the user quits Codex.
- `current` (aliases: `here`, `same-terminal`): launches `agy --conversation <id>` directly in the current terminal when run from an interactive TTY; inside an agent session on Windows (Claude Code, or the Codex CLI), closes that session and types `agy --conversation <id>` into the PowerShell that launched it, so the same terminal continues in agy — only when the session is identified for certain (for Codex: the conversation came from the CLI and exactly one Codex CLI session is open); otherwise copies `agy --conversation <id>` to the clipboard and says why.
  - When the output says the session closes and the terminal switches to agy, make that the **last action of your turn**: reply with one short line and end the turn. The session is closed a few seconds later.

## Output rules

- Preserve the Antigravity conversation ID, the exact `agy --conversation <id>` command, and the auto-open status verbatim.
- Large transcripts (over 8 KB) are automatically streamed to `agy` over `--input-format stream-json` stdin so Windows/POSIX command-line limits are never hit.
