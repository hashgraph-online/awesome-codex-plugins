---
name: e2e
description: Writes, migrates, runs, and debugs web, mobile, desktop, and Electron end-to-end tests with e2e (mixing agent.act goals with locator assertions), drives apps live over e2e mcp, and runs e2e explore bug bashes. Use when a project uses e2e or asks for end-to-end, browser, mobile, or agentic UI tests, suite migration to e2e, live app checks, or QA exploration.
---

# e2e

**Before any install or write**, list exact packages, paths and effects (including caches, reports and app data), explain why and wait for an explicit yes. Refusal or silence means read-only. Ask again for new changes.
Use the project's installed e2e version when available. With the plugin, pass `--skills none --mcp none` to init. Never add hooks, plugins, marketplaces, global settings or MCP registrations.

e2e runs UI and API tests that combine agent steps (`agent.act`, `agent.assert`, `agent.waitFor`, `agent.extract`) with deterministic locators and assertions (`app`, `context`, `screen`, `request`, `expect`) across `@e2e-dev/web`, `@e2e-dev/mobile`, `@e2e-dev/desktop`, and `@e2e-dev/electron`.

## Verify against bundled docs

Never guess e2e APIs, config keys, or CLI flags from memory. Full, version-matched documentation ships inside `node_modules/e2e/docs/` (types in `node_modules/e2e/dist/`, CLI help via `npx e2e --help`, online at https://e2e.com/docs when e2e is not installed yet). Read only the smallest relevant page before writing code:

| Task | Read in `node_modules/e2e/docs/` |
| --- | --- |
| Install, config, targets, services, models | `quickstart.mdx`, `reference/config.mdx`, `models.mdx`, `services.mdx` |
| Test structure, hooks, fixtures, auth sessions | `reference/test.mdx`, `fixtures.mdx`, `authentication.mdx` |
| Locators, actions, assertions, context, API tests | `reference/screen.mdx`, `reference/expect.mdx`, `reference/context.mdx`, `reference/request.mdx`, `api-testing.mdx` |
| Agent steps, budgets, replay cache, executors | `agent-steps.mdx`, `reference/agent.mdx`, `cache.mdx`, `agents.mdx` |
| Standalone `launch()` and replay after caught failures or provider outages | `core.mdx`, `reference/core.mdx`, `cache.mdx` |
| CLI flags, CI, reporters, filtering | `reference/cli.mdx`, `ci.mdx`, `reference/reporters.mdx` |
| Debugging failures & error codes | `debugging.mdx`, `reference/errors.mdx` |
| Migrating from Playwright, Cypress, etc. | `migrate/<runner>.mdx` (e.g. `migrate/playwright.mdx`, `migrate/cypress.mdx`) |
| Live MCP sessions, explore, engines | `reference/mcp.mdx`, `explore.mdx`, `web.mdx`, `mobile.mdx`, `desktop.mdx`, `electron.mdx` |

## Rules

- **No unsolicited setup:** ask before adding e2e if not requested, naming any existing runner. Inspect `e2e.config.ts`, `package.json`, and existing tests/fixtures first and reuse them.
- **Open the app first:** nothing launches automatically. Start every UI test with `await app.open()` (or `await screen.navigate('/path')`). Any `screen.*` call before that fails with `APP_NOT_OPEN`.
- On desktop, `screen` stays with the first window even if it briefly disappears from `context.screens()`. Use `context.waitForScreen({ title })` to work with another window.
- **Prefer `agent.act` when an agent is configured:** when `e2e.config.ts` configures a model or executor on `agents.default` (or a named agent), write normal user flows (forms, CRUD mutations, navigation, auth) with `agent.act`, pass dynamic values in `params` (wrapped in `unique()` for run-unique values), and end with a verifying `expect(...)` locator matcher or `agent.assert` so the replay cache records the step. Reserve `screen.*` actions for low-level mechanics (keyboard shortcuts, drag offsets, empty submits), `test.setup`/fixture login helpers, or model-less configs.
- **Structure (arrange -> act -> assert):** one top-level `describe` per feature, one behavior per test, and every `expect` / `agent.assert` at the end with no actions after them. Await all concurrent `agent.act` calls before the final check so it can confirm their recordings for replay. For mid-test readiness, use `await locator.waitFor()` - never `expect` mid-test and never sleep.
- **List mutations target the second item shown:** when testing edit, toggle, or delete on a list, arrange two items (`A`, then `B`), act on the **second item shown** (never the first), and assert the first item is unchanged.
- **Every test runs alone, twice:** never depend on state left by an earlier test. Own shared server data and cleanup in a `test.extend` fixture (`try`/`finally`), never at the end of a test body, and prefer `test.setup` sessions and API calls (`request`) for fast setup and teardown.
- **Desktop windows:** use `title` with `context.screens()` and `context.waitForScreen()`. Desktop windows have no URL, so a `url` filter never matches.
- For multiple users, request the `launch` fixture and call `await launch({ name: 'reviewer' })`. The runner disposes clients at teardown. Use `reviewer.dispose()` to release one early. Pick a unique name per test, even after disposal. Names are case-insensitive. Both `default` and `video` are reserved. Use `overrides` for per-client settings. To restore a saved `session`, list it in `sessions` on the test. Launching on another `target` requires a target without `app.command` and excludes saved sessions. See `reference/context.mdx`. Interactive MCP `run_code` has no `launch` fixture.
- **No secrets in test code:** declare passwords/tokens under `credentials` or `secrets` in `e2e.config.ts` and pass `credentials.user(name).password` or `secrets.get(name)` only to `.fill()` or `agent.act` `params`.
- **Locators are strict and lazy:** actions and `expect` auto-wait; `count()` and `isVisible()` read immediately; multiple matches fail with `LOCATOR_AMBIGUOUS` (narrow with `.filter({ hasText })` or scope to a container).
- **Migrating an existing suite:** read `node_modules/e2e/docs/migrate/<runner>.mdx` first, keep the old runner installed and green alongside e2e, port one slice at a time, and prove both suites pass.
- **Bug bashes (`e2e explore`):** read `node_modules/e2e/docs/explore.mdx`, plan short charters per area/persona, fan out `npx e2e explore`, and confirm each bug with a failing repro test tagged `bugbash`.
- Blocking the event loop does not extend the test timeout.
- **Fast debug loop and MCP:** rerun only the failing test with `npx e2e run tests/<file>.e2e.ts:<line> --action-timeout 5000 --retries 0` (keeping the replay cache on), and read `.e2e/results/<test>/trace.md` first; never edit `.e2e/`. Once green, drop `--action-timeout` and run the full suite (plus once with `--no-cache` for `agent.*`). Over `e2e mcp`, `open_session {engine: "@e2e-dev/web", app: {url}}` works without a config and `open_session {test: "tests/x.e2e.ts:12"}` stops on a failing screen. Report e2e bugs with `npx e2e feedback --type bug -m "<summary>" --repro "<steps>" --dry-run` and drop `--dry-run` only after the user agrees.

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

    await agent.act('Add two tasks named {first} and {second}', {
      params: { first: unique(first), second: unique(second) },
    });
    await screen.getByText(second).waitFor();

    await agent.act('Delete the task named {title}', { params: { title: unique(second) } });

    await expect(screen.getByText(second)).toBeHidden();
    await expect(screen.getByText(first)).toBeVisible();
  });
});
```
