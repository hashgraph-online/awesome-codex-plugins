---
name: agy-critique
description: Run an adversarial Antigravity CLI (agy) design and risk critique with schema-validated structured findings against local git changes or a branch diff. Use when the user asks Antigravity to critique architecture, challenge design choices, stress-test tradeoffs, or find subtle failure modes.
---

# Antigravity Design & Risk Critique

Run an adversarial critique pass through the Antigravity bridge. Unlike a standard code review, critique actively challenges design choices, assumptions, invariants, concurrency/failure modes, and tradeoffs, enforcing structured JSON output (`verdict`, `summary`, severity-ranked `findings`, and `next_steps`) via `--json-schema`.

## Locating the bridge script

Resolve the bridge command in order:

1. `../../scripts/agy-bridge.mjs` relative to this `SKILL.md` directory → `node "<BRIDGE>" ...`
2. `AGY_BRIDGE_SCRIPT` env var (if set) → `node "$AGY_BRIDGE_SCRIPT" ...`
3. `agy-bridge` on `PATH` (standalone skill install via `npm install -g git+https://github.com/CLYEH/agy-harnessless.git`) → `agy-bridge ...`

Run from the repository working directory (or pass `--cwd <repo-path>`).

## Execution rules

1. **Review-only constraint:** Do not fix issues or apply patches. After presenting the critique, stop and ask the user which issues (if any) they want addressed.
2. **Arguments & focus:**
   - Supports the same target selection as review: `--base <ref>`, `--scope auto|working-tree|branch`, repeatable `--add-dir <dir>` for multi-repo context, `--model <slug>`, `--effort low|medium|high|xhigh|max`.
   - Preserve any user focus text verbatim after the flags (do not weaken or rewrite it).
   - Leave `--model` and `--effort` unset unless the user explicitly asks for them.
3. **Foreground vs background:**
   - Foreground (default for small changes or explicit `--wait`):
     ```bash
     node "<BRIDGE>" critique --wait [flags...] [focus text]
     ```
   - Background (for large diffs or explicit `--background`):
     ```bash
     node "<BRIDGE>" critique --background [flags...] [focus text]
     ```
     Then report the queued job ID and how to check (`runs <id>`), view (`show <id>`), or stop (`stop <id>`).
4. **Presenting output:**
   - Present the rendered critique verbatim: verdict (`approve` or `needs-attention`), summary, findings ordered by severity with exact file paths and line ranges, recommendations, and next steps.
   - If the output starts with `Warning: this read-only run modified files:`, show that warning first and advise inspecting `git diff` / `git status`.
   - If `agy` is missing or unauthenticated, stop and direct the user to run `$agy` (`node "<BRIDGE>" check`).
