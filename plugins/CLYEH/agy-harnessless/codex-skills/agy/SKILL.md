---
name: agy
description: Manage and run the local Antigravity CLI (agy) bridge from any SKILL.md harness (Codex, Cursor, Windsurf, Grok Build, OpenCode, etc.) — check readiness/auth, inspect account quota usage, list available agy models and custom agents, search saved local Antigravity conversations across all directories, inspect or wait on background runs, view stored run outputs, stop active runs, or route to Antigravity review, critique, delegation, multimodal, and session-import workflows. Use when the user asks to check agy status/readiness, check agy quota/usage, list available agy models or agents, find or search local Antigravity sessions/conversations, list or show runs, stop a running job, transfer/import session context into agy, or work with the Antigravity CLI bridge.
---

# Antigravity CLI (`agy`) Bridge

Drive the local Antigravity CLI (`agy`) through the plugin's bundled Node bridge script. Runs are plugin-owned (PID + log + JSON state files; no daemon or broker).

## Locating the bridge script

Resolve the bridge command in order (so this skill works both inside a plugin/clone and as a standalone installed skill in any harness):

1. **Bundled plugin / full clone (preferred):** `../../scripts/agy-bridge.mjs` relative to the directory containing this `SKILL.md` → run `node "<BRIDGE>" ...`
2. **Environment override:** if `AGY_BRIDGE_SCRIPT` is set and exists → run `node "$AGY_BRIDGE_SCRIPT" ...`
3. **Global CLI on `PATH`:** if `agy-bridge` is on `PATH` (installed via `npm install -g git+https://github.com/CLYEH/agy-harnessless.git` or `npm link`) → run `agy-bridge ...`

Always run from the target repository's working directory (or pass `--cwd <repo-path>`). Do not shell out to raw `agy` directly when a bridge subcommand exists. If none of the three locations exist, direct the user to install `agy-bridge` globally (`npm install -g git+https://github.com/CLYEH/agy-harnessless.git`) or set `AGY_BRIDGE_SCRIPT`.

## Subcommand reference

| Goal | Command |
| --- | --- |
| Check Node, `agy`, and auth readiness | `node "<BRIDGE>" check --json` |
| Check Antigravity account quota usage | `node "<BRIDGE>" usage [--json]` |
| List available `agy` model slugs | `node "<BRIDGE>" models [--query <text>]` |
| List custom `agy` agents | `node "<BRIDGE>" agents [--json]` |
| Search saved local conversations (all directories) | `node "<BRIDGE>" conversations [--query <text>] [--deep] [--limit <n>\|--all]` |
| Read-only code review (see `$agy-review`) | `node "<BRIDGE>" review [--wait\|--background] [--base <ref>] [--scope auto\|working-tree\|branch] [--model <slug>] [--effort low\|medium\|high\|xhigh\|max] [--add-dir <dir>...]` |
| Adversarial design critique (see `$agy-critique`) | `node "<BRIDGE>" critique [--wait\|--background] [--base <ref>] [--scope auto\|working-tree\|branch] [--model <slug>] [--effort low\|medium\|high\|xhigh\|max] [--add-dir <dir>...] [focus text]` |
| Delegate task / resume / structured JSON / media (see `$agy-delegate`, `$agy-media`) | `node "<BRIDGE>" run [--background\|--wait] [--write] [--conversation <id>\|--resume-last\|--fresh] [--model <slug>] [--effort low\|medium\|high\|xhigh\|max] [--add-dir <dir>...] [--json-schema <schema>] [--agent <name>] [--remote-agent] [--project <id>] [--cwd <repo>] "<prompt>"` |
| Transfer current agent session/context into `agy` & optionally auto-open (see `$agy-import`) | `node "<BRIDGE>" import [--from auto\|claude\|codex\|grok\|cursor\|file\|text] [--source <path>] [--context "<summary>"] [--include-tools] [--open none\|new-window\|after-exit\|current] [--model <slug>] [--effort low\|medium\|high\|xhigh\|max] [--project <id>]` |
| List active & recent runs (with live stream progress) | `node "<BRIDGE>" runs [--all]` |
| Inspect or wait on a specific run | `node "<BRIDGE>" runs <run-id> [--wait] [--timeout-ms <ms>]` |
| Show stored output of a finished run | `node "<BRIDGE>" show [run-id]` |
| Stop an active background run | `node "<BRIDGE>" stop [run-id]` |
| Print full CLI help | `node "<BRIDGE>" --help` |

## Handling `check`

1. Run `node "<BRIDGE>" check --json` (or omit `--json` for the rendered report).
2. Present the readiness status (`ready`, `node`, `agy`, `auth`, `sessionRuntime`) clearly.
3. Preserve every item in `nextSteps` verbatim:
   - Missing `agy`: direct the user to the official Antigravity CLI installation instructions at `https://github.com/google-antigravity/antigravity-cli` (or setting `AGY_BINARY`) and preserve any `nextSteps` returned by `check --json`.
   - Unauthenticated `agy`: direct the user to run `agy` interactively once to log in (SSH sessions print an authorization URL) and verify with `agy models`.
   - Missing `node` on `PATH` or `.cmd`/`.bat` shim warning: report the exact `nextSteps` guidance.
4. Do not invent alternative install or auth flows.

## Handling `runs`, `show`, and `stop`

- `runs` (no run ID): keep the returned Markdown table compact and preserve run ID, kind, status, phase, elapsed/duration, conversation ID (`pending` while active), summary, and follow-up actions.
- `runs <run-id>` and `show [run-id]`: present the full output without condensing findings, file paths, line numbers, error messages, conversation IDs, or `agy --conversation <id>` resume hints.
- `stop [run-id]`: report the stop output verbatim; if kill delivery was not confirmed, preserve that warning prominently.
- If any stored output starts with `Warning: this read-only run modified files:`, show that warning first and recommend checking `git diff` / `git status` before trusting the result.
