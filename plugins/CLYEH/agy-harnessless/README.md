# Antigravity CLI (`agy`) Plugin Bundle

This directory contains the dual-host plugin bundle for **[agy-harnessless](https://github.com/CLYEH/agy-harnessless)** — a zero-dependency Node.js bridge invoking the official local [Antigravity CLI](https://github.com/google-antigravity/antigravity-cli) (`agy`) from **Claude Code**, **OpenAI Codex**, and any **`SKILL.md`** harness.

- **Claude Code manifest:** `.claude-plugin/plugin.json` (`/agy:*` commands, hooks, subagent)
- **OpenAI Codex manifest:** `.codex-plugin/plugin.json` (`codex-skills/`: `$agy`, `$agy-review`, `$agy-critique`, `$agy-delegate`, `$agy-media`)
- **Runtime:** `scripts/agy-bridge.mjs` (Node.js `>= 18.18` stdlib only, zero npm dependencies)

See the root [`README.md`](../../README.md) for full installation instructions, capabilities, and safety disclosures, and [`SECURITY.md`](./SECURITY.md) for the security model.

Licensed under Apache-2.0 (`./LICENSE`).
