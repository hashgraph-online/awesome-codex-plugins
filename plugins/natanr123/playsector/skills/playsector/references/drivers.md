# Driving a session

`sessions.py open <name>` prints an `endpoint` such as `http://127.0.0.1:41235`. Every driver below attaches to that endpoint over the Chrome DevTools Protocol (CDP) and acts in the profile's own browser context, with its cookies and sign-ins. None of them may launch the profile itself (rule 9 in SKILL.md).

Always write the endpoint with `127.0.0.1`, never `localhost`. Chrome listens on IPv4 only, and `localhost` can resolve to `::1` first.

Use the first driver that works:

1. **playwright-cli**, the default. It needs no configuration and drives several sessions at once.
2. **The Playwright MCP server**, when playwright-cli cannot be installed or the person prefers the MCP. It needs an MCP entry for the project and a restart of the agent, and drives one session at a time.
3. **A Playwright script**, for repeatable jobs, or when neither is available. Python's `playwright` package does not need Node.js.

## playwright-cli

[playwright-cli](https://github.com/microsoft/playwright-cli) is Microsoft's command-line driver for coding agents. Each attached browser is a named session, which suits several accounts at once.

```bash
playwright-cli attach --cdp=http://127.0.0.1:41235 --session=shop-admin
playwright-cli -s=shop-admin tab-new https://staging.shop.test/orders
playwright-cli -s=shop-admin snapshot
playwright-cli -s=shop-admin click e21
playwright-cli -s=shop-admin detach        # the browser keeps running
```

- Use the same name in `--session` as the session, so `-s=<name>` always means the same identity.
- After `sessions.py stop` or a restart the endpoint changes. Attach again with the new endpoint.
- Attach only to an endpoint from `open`. A `signin` window has none, on purpose.
- `detach` before the person signs in or answers a CAPTCHA in the window, and attach again to the same endpoint when they are done.
- `close`, `close-all`, `kill-all`, `delete-data` and `open` act on browsers playwright-cli launched. Never use them on an attached session. Use `detach`, then `sessions.py stop`.
- Do not run `playwright-cli list --all`. It prints the names and email addresses of every profile in the person's everyday browsers.
- playwright-cli writes snapshots and logs to `.playwright-cli/` in the working directory. Make sure the project ignores it in git; snapshots contain page text.
- Never type a password with it. It prints what it types, and most commands save a snapshot in `.playwright-cli/` that shows a filled password field. Use `sessions.py submit-password`.
- In a signed-in session, avoid `cookie-*`, `localstorage-*` and `sessionstorage-*` commands, which print values. Use `sessions.py inspect <name>` instead.

**When it is missing.** Ask the person to install it: `npm install -g @playwright/cli@latest`. Without permission for a global install, `npx @playwright/cli@latest <command>` runs the same CLI from npm's cache. Attached sessions carry over between calls, verified with 0.1.26. Projects with a recent Playwright also include it as `npx --no-install playwright cli`. If the person declines, use the MCP; without Node.js, use a Python script.

## The Playwright MCP server

Use the MCP when playwright-cli cannot be installed or the person prefers the MCP. When the agent starts the MCP, its entry decides whether it attaches to a running browser or launches its own. It attaches only with `--cdp-endpoint`, and none of its tools can attach later. The usual global entry, `npx @playwright/mcp@latest` without `--cdp-endpoint`, drives a separate, signed-out browser. Never use such an entry for a session, and never copy a session's login into its browser (`browser_set_storage_state`). That would put a live login in a profile not tied to one account.

1. **Check the entry that applies in this project.** Claude Code: `claude mcp get playwright`, which also shows its scope. Codex CLI: `codex mcp get playwright`. Antigravity CLI: `agy mcp list`. If its arguments include `--cdp-endpoint` with a port, use that port and go to step 4.
2. **Choose a port** that is free and that no other project's entry uses, for example one between 9300 and 9499. Projects that run at the same time need different ports. Ask the person if unsure.
3. **Add an entry for this project only, with the person's consent.** Never change the global entry. Every other project would then lose its browser whenever no session is open on that port.

   | Agent | Entry for this project only |
   | --- | --- |
   | Claude Code | In the project, run `claude mcp add playwright -- npx @playwright/mcp@latest --cdp-endpoint http://127.0.0.1:<port>`. The default scope, `local`, applies to this project only and takes precedence over a global `playwright` entry. Do not use `--scope project`, which writes the `.mcp.json` that everyone who clones the repository gets. |
   | Codex CLI | `codex mcp add` changes the global configuration. Add the entry to `.codex/config.toml` in the project instead: `[mcp_servers.playwright]` with `command = "npx"` and `args = ["-y", "@playwright/mcp@latest", "--cdp-endpoint", "http://127.0.0.1:<port>"]`. Codex reads that file only in trusted projects, and there it overrides the global entry. If git tracks the file, ask the person first, because the port is specific to this machine. |
   | Antigravity CLI | `agy mcp add` has no per-project option. Add a separate entry instead of changing `playwright`, such as `agy mcp add playwright-session -- npx @playwright/mcp@latest --cdp-endpoint http://127.0.0.1:<port>`, and use that entry's tools for sessions. |

   Other clients take the same `command` and `args` in their MCP settings. The `--` keeps the agent's CLI from reading the MCP's flags. Then ask the person to restart the agent, or to reconnect the server (`/mcp` in Claude Code).
4. **Open sessions on that port.** Pin a session to it, or pass the port when opening.

   ```bash
   sessions.py set shop-admin --port 9333              # this project's MCP port
   sessions.py open shop-admin                         # on 9333
   sessions.py open shop-buyer --port 9333 --replace   # switch: stops shop-admin, opens shop-buyer there
   ```

   The MCP reconnects on its next tool call, verified with `@playwright/mcp` 0.0.87. Read the signed-in identity again after every switch. While the person signs in in the session's window, make no MCP browser call. `sessions.py signin <name> <url>` takes the session off the port until `sessions.py open <name>` brings it back.
5. **Check the binding before trusting the tools.** The tab list from the MCP's `browser_tabs` must match `sessions.py status <name>`. If it does not, the MCP is driving another browser: check its `--cdp-endpoint` and restart it.

Notes:

- The MCP works in the session's current tab. In a session the person is also using, create your own tab first (`browser_tabs` with action `new`).
- `--redact-url-params code,access_token,id_token` keeps those URL values out of tool results. `--secrets <dotenv file>` lets the MCP type secrets that the model never sees.
- It writes logs and snapshots to `.playwright-mcp/` in the working directory. Ignore that folder in git.
- Do not add `--isolated` or `--storage-state` next to `--cdp-endpoint`. They make the MCP work in a new, empty context inside the session's browser, without its sign-ins. `--user-data-dir` belongs to launching, not attaching.
- Only one session at a time sits behind one MCP. To drive two sessions at once, use playwright-cli or a script, or register a second MCP entry on a second port.

## Scripts

Python (`pip install playwright`, no browser download needed to attach):

```python
from playwright.sync_api import sync_playwright

ENDPOINT = "http://127.0.0.1:41235"  # from `sessions.py open <name>`

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp(ENDPOINT)
    context = browser.contexts[0]  # the profile's context: its cookies and sign-ins
    page = context.new_page()  # a tab of your own
    page.goto("https://staging.shop.test/orders")
    # ...
    page.close()
    browser.close()  # disconnects; the session keeps running
```

Node:

```js
import { chromium } from 'playwright';

const browser = await chromium.connectOverCDP(process.env.SESSION_ENDPOINT);
const context = browser.contexts()[0];
const page = await context.newPage();
await page.goto('https://staging.shop.test/orders');
// ...
await page.close();
await browser.close(); // disconnects only
```

- `browser.new_context()` / `browser.newContext()` is a blank, incognito-like context without the sign-ins. Use it only for a storage state, as in [storage-state.md](storage-state.md).
- Take the endpoint from `sessions.py status <name>` at run time rather than hard-coding it. Pin a port (`create --port` or `set --port`) when a script needs a stable one.
- For several identities at once, connect to each session's endpoint. Each connection is independent.
- Set `NO_PROXY=127.0.0.1` if the environment defines an HTTP proxy, so the client does not send the CDP connection to the proxy.

## Headed or headless

Sessions open in a window by default. The person can watch, step in and sign in. `--headless` suits your own apps, CI and machines without a display, with these trade-offs:

- Headless Chrome reports `navigator.webdriver = true`, and some sites block or challenge it. Sign in in a window first: `sessions.py open <name> <url> --headed`.
- On Linux, headless and headed runs of one profile share the same OS-keyring cookie encryption (checked with Chrome 157), so a session signed in headed keeps working headless.
- A running browser keeps its mode. Stop it before opening it in the other mode.
