---
name: agy-review
description: Run a read-only Antigravity CLI (agy) code review against the local git working tree or a branch diff. Use when the user asks Antigravity (or agy) to review uncommitted changes, a branch diff, or PR changes.
---

# Antigravity Code Review

Run a read-only code review of local Git state through the Antigravity bridge (ephemeral `--settings` deny rules on `agy 1.5+` blocking `write_file(*)` / `edit_file(*)`, `--mode plan --sandbox`, READ-ONLY prompt preamble, `--add-dir <workspace>`, live `stream-json` progress, and post-run change detection).

## Locating the bridge script

Resolve the bridge command in order:

1. `../../scripts/agy-bridge.mjs` relative to this `SKILL.md` directory → `node "<BRIDGE>" ...`
2. `AGY_BRIDGE_SCRIPT` env var (if set) → `node "$AGY_BRIDGE_SCRIPT" ...`
3. `agy-bridge` on `PATH` (standalone skill install via `npm install -g git+https://github.com/CLYEH/agy-harnessless.git`) → `agy-bridge ...`

Run from the repository working directory (or pass `--cwd <repo-path>`).

## Execution rules

1. **Review-only constraint:** Do not modify files, apply patches, or auto-fix findings returned by the review. After presenting the review, stop and ask the user which issues (if any) they want fixed.
2. **Scope & flags:**
   - Default scope is `auto` (working tree if dirty, otherwise branch diff against default branch).
   - Pass `--base <ref>` or `--scope auto|working-tree|branch` when requested.
   - Pass repeatable `--add-dir <dir>` when the review needs cross-repository context (for example a companion backend/frontend repo or shared specs folder).
   - Pass `--model <slug>` and `--effort low|medium|high|xhigh|max` only when the user explicitly requests them. Leave unset by default so `agy` chooses its own defaults.
3. **Foreground vs background:**
   - If the user asks for `--wait` or foreground, or the diff is small (roughly 1-2 files), run synchronously:
     ```bash
     node "<BRIDGE>" review --wait [flags...]
     ```
   - If the user asks for `--background` or the diff is large/multi-directory and the user agrees to background execution, enqueue with the bridge's detached worker:
     ```bash
     node "<BRIDGE>" review --background [flags...]
     ```
     Then tell the user the job ID and how to check progress (`node "<BRIDGE>" runs <id>`) or stop (`node "<BRIDGE>" stop <id>`).
4. **Presenting output:**
   - Return Antigravity's review output verbatim, preserving findings, file paths, line numbers, and evidence boundaries.
   - If the output begins with `Warning: this read-only run modified files:`, display that warning first and advise checking `git diff` / `git status` before trusting the result.
   - If `agy` is missing or unauthenticated, stop and direct the user to run a readiness check (`$agy` / `node "<BRIDGE>" check`).
