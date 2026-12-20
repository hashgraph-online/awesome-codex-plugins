---
name: agy-delegate
description: Delegate debugging, root-cause investigation, implementation, cross-repo work, structured JSON extraction, Google Grounded web research, Google Workspace (Docs/Drive/Sheets/Slides) or agy-installed plugin workflows, or multimodal tasks to Antigravity CLI (agy), or search and resume any local Antigravity conversation across directories through the bridge runtime. Use when the user asks to delegate a task to Antigravity, get a second implementation or diagnosis pass from agy, find and continue a previous local Antigravity session/conversation, leverage agy's native web search / Google Workspace / installed plugins, or run a schema-validated extraction via agy.
---

# Antigravity Delegate

Hand off an investigation, implementation, follow-up, or multimodal task to the local Antigravity CLI (`agy`) via the bridge `run` subcommand.

## Locating the bridge script

Resolve the bridge command in order:

1. `../../scripts/agy-bridge.mjs` relative to this `SKILL.md` directory → `node "<BRIDGE>" ...`
2. `AGY_BRIDGE_SCRIPT` env var (if set) → `node "$AGY_BRIDGE_SCRIPT" ...`
3. `agy-bridge` on `PATH` (standalone skill install via `npm install -g git+https://github.com/CLYEH/agy-harnessless.git`) → `agy-bridge ...`

Run from the repository working directory (or pass `--cwd <repo-path>`).

## Execution rules

1. **Read-only vs write policy:**
   - The bridge `run` CLI is **read-only** by default (ephemeral `--settings` deny rules for `write_file(*)` / `edit_file(*)` on `agy 1.5+`, `--mode plan --sandbox`, READ-ONLY prompt preamble, and post-run change detection).
   - Add `--write` (which maps to `agy --dangerously-skip-permissions`) when the user asks Antigravity to make code edits, fix bugs, or generate image files.
   - Omit `--write` when the user asks for read-only diagnosis, research, Google Grounded web search, or media analysis without modifying repository files.
2. **Model, effort, and advanced harness controls:**
   - Leave `--model` and `--effort` unset by default unless the user explicitly asks for them. Accepted effort values: `low`, `medium`, `high`, `xhigh`, `max`.
   - If the user asks for a model by informal name or wants to see available models, run `node "<BRIDGE>" models [--query <text>]` first to pick an exact model slug.
   - **Multi-workspace context:** pass repeatable `--add-dir <dir>` whenever `agy` needs to read or compare files outside the primary workspace (e.g., companion repos, shared docs, or external media folders).
   - **Structured output:** pass `--json-schema <json-or-file>` when you need guaranteed schema-valid JSON back from a delegated extraction, audit, or classification task.
   - **Custom / remote agents:** pass `--agent <name>` (discoverable via `node "<BRIDGE>" agents`), `--remote-agent`, or `--project <id-or-name>` only when explicitly requested.
   - **Multimodal rule:** When the task involves images, PDFs, audio, video, or image generation (`generate_image`), prefer `$agy-media` and **do not pass `--model`** unless the user explicitly requests one — audio and video understanding require the default Gemini model.
3. **Finding and resuming local conversations (current repo or cross-workspace):**
   - **Resume an explicit conversation ID:** pass `--conversation <id>` (do not combine with `--resume-last` or `--fresh`). If the target session belongs to another directory/repository, pass `--cwd <target-repo>` so `agy` receives the right `--add-dir` workspace.
   - **Find a local session across all workspaces first:** when the user describes a past conversation without giving its ID, search saved conversations:
     ```bash
     node "<BRIDGE>" conversations --query "<keywords>"
     ```
     If title/ID search finds nothing, retry with `--deep` to also search saved transcript contents:
     ```bash
     node "<BRIDGE>" conversations --query "<keywords>" --deep
     ```
     If multiple plausible conversations match, present the candidate table (ID, modified time, title, snippet) and ask the user which one to resume before calling `run --conversation <id>`. If one exact match is unambiguous, proceed to resume it.
   - **Resume the latest delegate run in the current repository:** check `node "<BRIDGE>" run-resume-candidate --json` and pass `--resume-last` (or `--fresh` for a new thread).
   - If the bridge reports `Conversation <id> was not found`, inform the user the conversation is gone and suggest retrying with `--fresh` or searching again with `conversations`.
4. **Foreground vs background:**
   - Foreground for clearly bounded requests:
     ```bash
     node "<BRIDGE>" run [--write] [--conversation <id>|--resume-last|--fresh] [--model <slug>] [--effort <level>] [--cwd <repo>] "<task prompt>"
     ```
   - Background (`--background`) for long, open-ended, or multi-step work so the bridge records both `bridgePid` and `agentPid` and can be monitored with `runs` or stopped cleanly with `stop`.
   - For long or multiline prompts containing quotes, pass `--prompt-file <path>` or pipe via stdin instead of shell-quoting a giant string.
5. **Strict fidelity on output & failure:**
   - Present Antigravity's returned output faithfully, preserving file paths, line numbers, conversation IDs, and `agy --conversation <id>` resume hints.
   - If the output begins with `Warning: this read-only run modified files:`, surface that warning first and advise checking `git diff`.
   - **Never fabricate a substitute answer:** If `agy` fails or cannot be invoked, report the error/stderr clearly and stop — do not silently complete the delegated task yourself unless the user explicitly asks you to take over.
   - If `agy` is missing or unauthenticated, direct the user to run `$agy` (`node "<BRIDGE>" check`).
