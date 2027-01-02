# Storage state

A Playwright storage state file holds cookies and localStorage as JSON. Anyone who has the file is signed in as that account until the cookies expire. Treat it like a password.

```json
{
  "cookies": [{"name": "sid", "value": "…", "domain": ".shop.test", "path": "/", "expires": 1767225600,
               "httpOnly": true, "secure": true, "sameSite": "Lax"}],
  "origins": [{"origin": "https://staging.shop.test", "localStorage": [{"name": "token", "value": "…"}]}]
}
```

## When to use one

| Need | Use |
| --- | --- |
| An agent or script acting as the account now | The session itself: attach to its endpoint. No file needed |
| Headless Playwright tests that start signed in | An exported state per role, or a login setup project |
| A login that needs a person (2-step, SSO, CAPTCHA) reused by tests | Sign in once in a session, then export |
| Many parallel, isolated contexts with the same login | Export once, then `browser.new_context(storage_state=…)` per worker |
| Copying a login into another session | `export-state`, then `import-state` |

Programmatic login with test credentials (a Playwright setup project that signs in and saves the state each run) needs no exported file and never goes stale. Prefer it when the app allows it. Export from a session when a person has to sign in.

## Export

```bash
sessions.py export-state shop-admin --origin https://staging.shop.test --out playwright/.auth/admin.json
```

- The session must be running. Export reads cookies through the DevTools protocol. It reads localStorage from a hidden, blank page served locally at each origin, so no request reaches the site and no site code runs.
- Only cookies for the given origins are saved: the host, its parent domains and its subdomains. Add an `--origin` for every site the login needs, such as a separate API or SSO domain, or pass `--all-cookies`.
- Without `--origin`, the sites of the open tabs are used.
- Partitioned (CHIPS) cookies are skipped and counted in `skipped_partitioned_cookies`.
- IndexedDB and sessionStorage are not saved. If the app keeps its login there, attach to the session, or save from a script with Playwright: `context.storage_state(path=…, indexed_db=True)`.
- A path inside a git repository must be ignored and untracked, for example with `playwright/.auth/` in `.gitignore`. Otherwise the helper refuses to write. Files are written atomically and owner-only.
- Watch `first_cookie_expiry` in the result. When tests start failing with sign-in pages, open the session. If it is signed out, sign in again in its window, and export again.

## Playwright Test

One project per role:

```ts
// playwright.config.ts
import { defineConfig } from '@playwright/test';

export default defineConfig({
  projects: [
    { name: 'admin', use: { storageState: 'playwright/.auth/admin.json' } },
    { name: 'buyer', use: { storageState: 'playwright/.auth/buyer.json' } },
  ],
});
```

Two roles in one test:

```ts
import { test, expect } from '@playwright/test';

test('admin sees the buyer order', async ({ browser }) => {
  const buyer = await browser.newContext({ storageState: 'playwright/.auth/buyer.json' });
  const admin = await browser.newContext({ storageState: 'playwright/.auth/admin.json' });
  const order = await buyer.newPage();
  // ... place an order as the buyer, then check it as the admin
  await buyer.close();
  await admin.close();
});
```

Python with pytest-playwright:

```python
import pytest


@pytest.fixture
def admin_page(browser):
    context = browser.new_context(storage_state="playwright/.auth/admin.json")
    yield context.new_page()
    context.close()
```

## Other consumers

- **playwright-cli** sessions it launched itself: `playwright-cli -s=worker1 state-load playwright/.auth/admin.json`.
- **Playwright MCP**, for an isolated browser of its own: `--isolated --storage-state playwright/.auth/admin.json`. That browser is separate from every session.

## Import

```bash
sessions.py import-state shop-copy playwright/.auth/admin.json [--origin https://staging.shop.test]
```

This adds the file's cookies and localStorage to a running session; `--origin` limits it to those sites. Reload open tabs of those sites afterwards. Some sites end a login when it is used from two browsers at once, so a copied login can sign the original out.

## CI

- Prefer a dedicated test account and a login step in the pipeline to a state exported from a person's session.
- If you must ship a state file, keep it in the CI system's encrypted secrets. At job start write it to a temporary file, owner-only, and delete it at the end. Never print it, cache it or upload it as an artifact. Scope it to the needed origins.
- Traces, videos and screenshots of signed-in runs can reveal tokens and personal data. Keep such artifacts private and short-lived.
