---
name: create-verification-skill
description: Generate a project-local verify-<app> skill and feature map on top of e2e so any coding agent can launch the app, run a smoke doctor check, exercise features over e2e mcp or tests, keep evidence, and explore/bug bash it. Use for /create-verification-skill or "make a verification skill for this repo".
disable-model-invocation: true
---

# Create a verification skill

**Before any install or write**, list exact packages, paths and effects (including caches, reports and app data), explain why and wait for an explicit yes. Refusal or silence means read-only. Ask again for new changes.
Use the project's installed e2e version when available. With the plugin, pass `--skills none --mcp none` to init. Never add hooks, plugins, marketplaces, global settings or MCP registrations.

Generate a project-local proof recipe at `.agents/skills/verify-<app>/` built on e2e, written for the next agent reading it cold mid-task.

Read the sibling `e2e` skill first (`../e2e/SKILL.md` beside this skill, `.agents/skills/e2e/SKILL.md`, `.claude/skills/e2e/SKILL.md`, or `node_modules/e2e/skills/e2e/SKILL.md` once step 1 installs e2e) and link to it instead of restating e2e rules. Full version-matched e2e docs live in `node_modules/e2e/docs/`.

## 1. Inspect the repo first

Answer these from the codebase; ask the user only what you cannot observe:

- **Surface:** web UI or HTTP API (`@e2e-dev/web`), iOS/Android (`@e2e-dev/mobile`), Electron (`@e2e-dev/electron`), or native macOS/Windows desktop (`@e2e-dev/desktop`). One skill per primary surface. If the repo has no drivable surface (CLI, library, batch job), stop without writing files and report why.
- **Run & isolate:** build/start command, ports, env vars, seed data, demo accounts, and whether multiple instances can run side by side (a port read from an env var for each copy, or `reuseExisting: true` / a "do not double-drive" rule for a shared DB or single simulator).
- **e2e state:** check `e2e.config.*`, `package.json`, `.agents/skills/e2e/`, MCP config (`.mcp.json`, `.cursor/mcp.json`, `.codex/config.toml`), and any existing Playwright/Cypress tests (great source for locators, seeds, and sign-in). If e2e is missing, ask before setting it up with the quickstart (https://e2e.com/docs/quickstart).
- **Side effects & name:** note external stores/logs to verify (DB rows, files, sent emails) and pick lowercase `<app>` from package/repo name.

If the checkout does not build or start as-is, fix or report that before generating. If `.agents/skills/verify-<app>/` already exists, update only what drifted and add missing features.

## 2. Write `.agents/skills/verify-<app>/SKILL.md`

Include YAML frontmatter (`name: verify-<app>` and a `description` naming the app, surface, and trigger). If `.claude/skills/` exists, add a relative symlink `.claude/skills/verify-<app>` -> `../../.agents/skills/verify-<app>`. Fill every section with concrete repo facts (zero placeholders). Commands here use `npx --no-install e2e`, which stops instead of downloading a missing e2e. In a pnpm, Yarn or Bun project, use `pnpm exec e2e`, `yarn exec -- e2e` or `bunx --no-install e2e`.

- **Read first:** pointer to the existing `e2e` skill path found during inspection (`.agents/skills/e2e/SKILL.md`, `.claude/skills/e2e/SKILL.md`, or `node_modules/e2e/skills/e2e/SKILL.md`), `e2e.config.*`, and the `tests` glob.
- **Launch:** exact start/readiness path (the app's `server()` service via `npx --no-install e2e run` / `open_session`, or manual dev command + readiness check), required ports/env/seeds.
- **Doctor:** read-only health check: `npx --no-install e2e list` (validates config) + a model-free smoke test (`tests/smoke.e2e.ts`, create one if missing; for signed-in apps, consume a saved session so auth restore is checked too).
- **Drive:** when to use live `e2e mcp` (`open_session`, `observe`, `run_code`, `locate`) vs scripted tests under `tests/`, naming credentials, sessions, and stable locator patterns.
- **Evidence:** `.e2e/report.json`, `.e2e/results/<test>/trace.md` (`--trace on`, `--video`), named screenshots, and `--output .e2e/proof/<name>` so later runs do not wipe proof. Require real user paths, action + end-state verification, and checking side-effect stores.
- **Explore / bug bash:** how to run `npx --no-install e2e explore` using charters from `features/` (noting local limitations, personas, `.e2e/bugbash/` in `.gitignore`, and confirming findings with failing repro tests tagged `bugbash`).
- **Cleanup:** stop only processes you started (the runner and `close_session` handle theirs), remove scratch data/scaffolding, never delete proof artifacts.

## 3. Seed `.agents/skills/verify-<app>/features/`

Create `features/README.md` (table of feature, route, test file, status `tested` | `untested`) plus one file per primary user-facing feature (top 3-5 first). Each feature file uses:

```md
# <Feature>
## Sub-features
## How to get to it (user POV)
## Driving it with e2e
## Proof
## Charters
slug|target|agent|one-sentence explore goal (note --session if signed in)
## Gotchas
```

## 4. Prove the skill once before handing over

Run its own steps from the project shell and fix anything that fails (cleaning up after failed attempts too):

1. Run **Doctor** (`npx --no-install e2e list` and the smoke test) - both exit `0`.
2. Run one mapped feature test (write it first if missing).
3. If a model is configured, run one charter with `npx --no-install e2e explore '<charter>' --target <target> --agent <agent> --max-steps 3 --output .e2e/bugbash/<slug>` (plus `--session` if needed, using the charter's `target` and `agent` fields) and verify `run.explore` in `report.json` executed the charter rather than aborting. Without a model, note exploration as unproven.
4. Run **Cleanup** and confirm proof artifacts remain intact.

## 5. Hand over

Report the created skill path, mapped features and test status, charters, proof results, and evidence paths. Never put secrets in generated files (name `credentials`/`secrets` entries from `e2e.config.*`), and do not commit unless asked.
