---
name: e2e
description: Writes, migrates, runs, and debugs web, mobile, desktop, and Electron end-to-end tests with e2e (mixing agent.act goals with locator assertions), drives apps live over e2e mcp, and runs e2e explore bug bashes. Use when a project uses e2e or asks for end-to-end, browser, mobile, or agentic UI tests, suite migration to e2e, live app checks, or QA exploration.
---

# e2e

**Before any install or write**, list exact packages, paths and effects (including caches, reports and app data), explain why and wait for an explicit yes. Refusal or silence means read-only. Ask again for new changes.
Use the project's installed e2e version when available. With the plugin, pass `--skills none --mcp none` to init. Never add hooks, plugins, marketplaces, global settings or MCP registrations.

e2e runs UI and API tests that combine agent steps (`agent.act`, `agent.assert`, `agent.waitFor`, `agent.extract`) with deterministic locators and assertions (`app`, `context`, `screen`, `request`, `expect`) across `@e2e-dev/web`, `@e2e-dev/mobile`, `@e2e-dev/desktop`, and `@e2e-dev/electron`.

## Verify against bundled docs

Never guess e2e APIs, config keys, or CLI flags from memory. Full, version-matched documentation ships inside `node_modules/e2e/docs/` (types in `node_modules/e2e/dist/`, CLI help via `npx --no-install e2e --help`, online at https://e2e.com/docs when e2e is not installed yet). Read only the smallest relevant page before writing code. Commands in this skill use `npx --no-install e2e`, which stops instead of downloading a missing e2e. In a pnpm, Yarn or Bun project, use `pnpm exec e2e`, `yarn exec -- e2e` or `bunx --no-install e2e`.

Pages by task:

| Task | Read in `node_modules/e2e/docs/` |
| --- | --- |
| Install, config, targets, services, models | `quickstart.mdx`, `reference/config.mdx`, `models.mdx`, `services.mdx` |
| Test structure, hooks, fixtures, auth sessions | `reference/test.mdx`, `fixtures.mdx`, `authentication.mdx` |
| Local and hosted mobile sessions, device support and cleanup | `mobile.mdx`, `reference/mobile.mdx` |
| Locators, role filters, state reads, actions, assertions, context, multi-user, API tests | `reference/screen.mdx`, `reference/expect.mdx`, `reference/context.mdx`, `reference/request.mdx`, `api-testing.mdx` |
| Screenshots and experimental video assertions | `visual-testing.mdx`, `reference/expect.mdx`, `reference/security.mdx` |
| Agent steps, budgets, replay cache, executors | `agent-steps.mdx`, `reference/agent.mdx`, `cache.mdx`, `agents.mdx` |
| Standalone core (`@e2e-dev/core`) | `core.mdx`, `reference/core.mdx` |
| CLI flags, CI, reporters, combined `--last-failed` reports | `reference/cli.mdx`, `ci.mdx`, `reference/reporters.mdx` |
| Filter tests by a pull request diff or a JSON selection | `filters.mdx`, `reference/cli.mdx`, `reference/runner.mdx` |
| Debugging failures & error codes | `debugging.mdx`, `reference/errors.mdx` |
| Migrating from Playwright, Cypress, etc. | `migrate/<runner>.mdx` (e.g. `migrate/playwright.mdx`, `migrate/cypress.mdx`) |
| Upgrading e2e from 0.26 | `upgrading.mdx`, `node_modules/e2e/CHANGELOG.md` |
| Live MCP sessions, explore, engines | `reference/mcp.mdx`, `explore.mdx`, `web.mdx`, `reference/web.mdx`, `mobile.mdx`, `reference/mobile.mdx`, `desktop.mdx`, `reference/desktop.mdx`, `electron.mdx`, `reference/electron.mdx` |

## Rules

- **Setup:** Reuse the config, dependencies, tests and fixtures. Unless asked to add e2e, name the existing runner and ask first. For a fresh install, omit the version for engine packages like `@e2e-dev/web`. They're versioned independently of `e2e`. If the project pins `e2e`, check the engine's peer dependencies.
- **Provider choice:** For setup or migration, honor an explicit choice, including locators only. Otherwise reuse the configured provider. If none is set, ask which login to use for agent steps (Claude Code, Codex, GitHub Copilot, ChatGPT, OpenCode Console or SuperGrok) before offering a local model or API access. Stop and wait for the answer before running init, editing config or writing tests. Silence and missing API keys aren't opt-outs. Never request secrets.
- **The engine takes the app:** write `web({ app: { url } })` or `mobile({ platform, app: { bundleId } })`. A target has no `app` or `command`; it holds `appIdentity`, `environment`, and `needs`. To have the runner start a dev server, declare it in `services` with `server()` from `e2e` and point `web({ app: { service } })` at it. See `reference/config.mdx#server`.
- **Open the app first:** nothing launches automatically. Start every UI test with `await app.open()` (or `await screen.navigate('/path')`). Any `screen.*` call before that fails with `APP_NOT_OPEN`.
- **User flows:** With a model or executor on `agents.default` or a named agent, prefer `agent.act` for forms, CRUD, navigation and auth. Pass values in `params`. Use `unique()` for fresh field inputs and plain values for choices and targets. End with a locator assertion or `agent.assert` on the outcome the test guarantees, such as a single payment. Use `screen.*` for low-level actions, setup or agent-free tests.
- **Structure (arrange -> act -> assert):** one top-level `describe` per feature, one behavior per test, and every `expect` / `agent.assert` at the end with no actions after them (except asserting transient state held between `screen.mouse.down()` and `screen.mouse.up()`, such as a drag preview). Outside a held drag, use `await locator.waitFor()` for mid-test readiness instead of `expect`, and never sleep.
- **List checks:** Wait for the list or table to finish loading, then check the rows within it. Check order only when required. For a full list comparison, count how many times each row appears. See the bundled `reference/screen.mdx` and `reference/expect.mdx`.
- **List mutations target the second item shown:** when testing edit, toggle, or delete on a list, arrange two items (`A`, then `B`), act on the **second item shown** (never the first), and assert the first item is unchanged.
- **Every test runs alone, twice:** never depend on state left by an earlier test. Own shared server data and cleanup in a `test.extend` fixture (`try`/`finally`), never at the end of a test body, and prefer `test.setup` sessions and API calls (`request`) for fast setup and teardown.
- **No secrets in test code:** declare passwords/tokens under `credentials` or `secrets` in `e2e.config.ts` and pass `credentials.user(name).password` or `secrets.get(name)` only to `.fill()` or `agent.act` `params`. Keep tags free of secrets.
- **Locators are strict and lazy:** actions and `expect` auto-wait; `count()` and `isVisible()` read immediately; multiple matches fail with `LOCATOR_AMBIGUOUS` (narrow with `.filter({ hasText })` or scope to a container).
- **Migrating an existing suite:** read `node_modules/e2e/docs/migrate/<runner>.mdx` first, keep the old runner installed and green alongside e2e, port one slice at a time, and prove both suites pass.
- **Safe targets and data:** test local or preview apps with synthetic data. Ask before a test or exploration touches production, uses a real account, spends money or messages people. Agent steps can send page text and screenshots to the configured model provider. Check reports, traces and videos for private data before sharing them.
- **Bug bashes (`e2e explore`):** read `node_modules/e2e/docs/explore.mdx`, plan short charters per area/persona, fan out `npx --no-install e2e explore`, and confirm each bug with a failing repro test tagged `bugbash`.
- **Fast debug loop and MCP:** rerun only the failing test with `npx --no-install e2e run tests/<file>.e2e.ts:<line> --action-timeout 5000 --retries 0` (keeping the replay cache on), and read `.e2e/results/<test>/trace.md` first; never edit `.e2e/`. Once green, drop `--action-timeout` and run the full suite (plus once with `--no-cache` for `agent.*`). Over `e2e mcp`, `open_session {engine: {package: "@e2e-dev/web", options: {app: {url}}}}` works without a config and `open_session {test: "tests/x.e2e.ts:12"}` stops on a failing screen. Report e2e bugs with `npx --no-install e2e feedback --type bug -m "<summary>" --repro "<steps>" --dry-run` and drop `--dry-run` only after the user agrees.

## Choose test cases

Before writing tests, list the cases each requirement needs. Give each behavior its own test and setup.

- **Inputs:** try each allowed limit and the first value outside it. Where relevant, try empty, whitespace-only, zero, negative and fractional values.
- **Uniqueness:** try a duplicate of a record the test just created, even if the app also has seeded records.
- **Row actions:** repeat each action with each filter, search or sort active. Hide or move an earlier row, act on the second visible row and check which records changed. For filters, also cover groups where all, some or no rows match.
- **Totals:** use at least three counted items with different values and one excluded item. Check the exact result.
- **Rejections:** check the error and that the protected state stayed unchanged. In a separate test, retry with valid input immediately after rejection and verify success.
- **State changes:** test the reverse action from its own starting state. Reload to check persistence. After sign-out, revisit a protected page.
- **Fixed sets:** check the full set and exercise each member that has its own behavior.

Before finishing, match each planned case to an assertion that would fail if the app broke that behavior.

## Example

```ts
import { test as base } from '@e2e-dev/web';
import { credentials, describe, expect, unique } from 'e2e';

const test = base.extend<{ signedIn: { runId: string } }>({
  signedIn: async ({ app, context, request, screen }, use) => {
    const runId = String(Date.now());
    await app.open();
    await screen.getByLabel('Email').fill(credentials.user('demo').username);
    await screen.getByLabel('Password').fill(credentials.user('demo').password);
    await screen.getByRole('button', 'Sign in').tap();
    await screen.getByRole('heading', 'Tasks').waitFor();
    try {
      await use({ runId });
    } finally {
      const cookie = (await context.cookies('/api/tasks')).map((c) => `${c.name}=${c.value}`).join('; ');
      const cleaned = await request.delete(`/api/tasks?prefix=${runId}`, {
        ...(cookie ? { headers: { cookie } } : {}),
        redirect: 'manual',
      });
      expect(cleaned).toBeOK();
    }
  },
});

describe('Tasks', () => {
  test('deletes the second task without affecting the first', async ({ signedIn, agent, screen }) => {
    const first = `${signedIn.runId} First task`;
    const second = `${signedIn.runId} Second task`;

    for (const title of [first, second]) {
      await agent.act('Enter {title} and tap Add task', { params: { title: unique(title) } });
      await screen.getByText(title).waitFor();
    }

    const row = screen.getByRole('listitem').filter({ hasText: second });
    await row.getByRole('button', 'Delete').tap();

    await expect(screen.getByText(second)).toBeHidden();
    await expect(screen.getByText(first)).toBeVisible();
  });
});
```
