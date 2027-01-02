<p align="center">
  <img alt="BrowserControl: a smiling retro computer mascot between two web pages whose buttons and fields carry numbered red boxes" src="https://raw.githubusercontent.com/adityasasidhar/browsercontrol/main/assets/banner.png" width="100%"/>
</p>

<!-- mcp-name: io.github.adityasasidhar/browsercontrol -->

<h3 align="center">Give your AI agent a real browser</h3>

<p align="center">
  Set of Marks browser automation · MCP server · <b>39 tools</b>
</p>

<p align="center">
  <a href="https://pypi.org/project/browsercontrol/"><img src="https://img.shields.io/pypi/v/browsercontrol?label=pypi&color=ef4444" alt="PyPI"></a>
  <a href="https://pypi.org/project/browsercontrol/"><img src="https://img.shields.io/pypi/pyversions/browsercontrol" alt="Python"></a>
  <a href="https://pepy.tech/projects/browsercontrol"><img src="https://static.pepy.tech/badge/browsercontrol" alt="Total downloads"></a>
  <a href="https://github.com/adityasasidhar/browsercontrol/blob/main/LICENSE"><img src="https://img.shields.io/github/license/adityasasidhar/browsercontrol" alt="MIT license"></a>
  <a href="https://glama.ai/mcp/servers/adityasasidhar/browsercontrol"><img src="https://glama.ai/mcp/servers/adityasasidhar/browsercontrol/badges/score.svg" alt="adityasasidhar/browsercontrol MCP server"></a>
  <a href="https://serverdex.io/server/io-github-adityasasidhar-browsercontrol?utm_source=badge"><img src="https://serverdex.io/brand/badge.svg" height="20" alt="BrowserControl — listed on Serverdex"></a>
  <a href="https://lobehub.com/mcp/adityasasidhar-browsercontrol"><img src="https://lobehub.com/badge/mcp/adityasasidhar-browsercontrol" alt="BrowserControl on LobeHub"></a>
  <a href="https://mcpservers.org/servers/adityasasidhar/browsercontrol"><img src="https://mcpservers.org/badge.svg" height="20" alt="Listed on mcpservers.org"></a>
  <br>
  <a href="https://adityasasidhar.github.io/browsercontrol/"><img src="https://img.shields.io/badge/docs-read_the_guide-7c5cff?logo=readthedocs&logoColor=white" alt="Documentation"></a>
  <a href="https://adityasasidhar.github.io/browsercontrol/reference/"><img src="https://img.shields.io/badge/MCP-39_tools-7c5cff?logo=modelcontextprotocol&logoColor=white" alt="39 MCP tools"></a>
  <a href="https://adityasasidhar.github.io/browsercontrol/llms.txt"><img src="https://img.shields.io/badge/llms.txt-for_agents-555?logo=markdown&logoColor=white" alt="llms.txt"></a>
  <a href="https://registry.modelcontextprotocol.io/v0/servers?search=io.github.adityasasidhar/browsercontrol"><img src="https://img.shields.io/badge/MCP_Registry-listed-555" alt="MCP Registry"></a>
</p>

<p align="center">
  <a href="https://adityasasidhar.github.io/browsercontrol/guide/quickstart">Quickstart</a> ·
  <a href="https://adityasasidhar.github.io/browsercontrol/recipes/">Recipes</a> ·
  <a href="https://github.com/adityasasidhar/browsercontrol/blob/main/README.es-ES.md">Español</a>
</p>

<p align="center">
  <b>BrowserControl is an <a href="https://modelcontextprotocol.io">MCP</a> server that lets Claude, Codex, Cursor, VS Code, or any other MCP client drive a real Chromium or Firefox browser on your machine.</b>
  After acting on a page, the agent gets back a screenshot with a <b>numbered box on every button, link, and field</b>, plus the same list as text.
  To press the button marked 5, it calls <code>click(5)</code>. No CSS selectors, no guessing coordinates.
</p>

<p align="center">
  <b>Runs locally. Keeps your logins. Works on any site, including iframes and shadow DOM.</b>
</p>

<p align="center">
  <img alt="Real recording on nationalrail.co.uk: the agent rejects the cookie banner, opens the journey planner, types Kings Cross and Edinburgh into numbered fields and picks each station from the suggestions, unticks a Booking.com box, and gets times and prices, while a transcript beside the browser shows each BrowserControl tool call" src="https://raw.githubusercontent.com/adityasasidhar/browsercontrol/main/assets/demo.webp" width="100%">
</p>

## Benchmark

The same agent and model on two public benchmarks, with only the browser server changed. [REAL](https://github.com/agi-inc/agisdk) has everyday tasks on working copies of popular sites, such as booking a table or answering email. [MiniWoB++](https://miniwob.farama.org/) has small tasks, such as filling in forms, picking dates and dragging items.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/adityasasidhar/browsercontrol/main/assets/benchmark-dark.png">
  <img alt="Bar charts comparing BrowserControl, Playwright MCP and Chrome DevTools MCP, in that order. REAL, 100 tasks. Tasks passed: 71%, 64%, 59%. Steps per task: 21.7, 28.2, 29.4. Input tokens per task: 470K, 796K, 1.09M. Cost per task: $0.0073, $0.0101, $0.0127. Median time: 72, 68, 77 seconds. MiniWoB++, 34 tasks, three rounds. Tasks passed: 98%, 95%, 91%. Steps per task: 6.7, 10.5, 11.0. Input tokens per task: 69K, 91K, 153K. Cost per task: $0.0023, $0.0024, $0.0036. Median time: 14.4, 21.0, 23.2 seconds." src="https://raw.githubusercontent.com/adityasasidhar/browsercontrol/main/assets/benchmark-light.png" width="100%">
</picture>

<sub>Per task, with cost at list price: OpenCode with DeepSeek V4.1 Flash, `@playwright/mcp` 0.0.88, `chrome-devtools-mcp` 1.17.0, and OpenCode's own on-demand tool loading turned off, December 2026 to January 2027. **REAL:** one round on 100 of its 121 tasks (10 were offline, and 11 had scoring we couldn't rely on). BrowserControl's lead over Playwright in tasks passed could be chance, and its mean time was the longest: 85s, against 74s and 73s. Six of the tasks could not be passed by any server. **MiniWoB++:** BrowserControl was improved using these same tasks and ran later than the other two, so times are approximate, and the differences in tasks passed could be chance. To run it yourself, see [`evals/`](https://github.com/adityasasidhar/browsercontrol/tree/main/evals).</sub>

## Install

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). Everything else, including the browser, is set up on first run.

**Codex** (installs the local MCP server and the BrowserControl skill):

```bash
codex plugin marketplace add adityasasidhar/browsercontrol
codex plugin add browsercontrol@browsercontrol
```

**Claude Code** (installs the server and a skill that teaches Claude to use it):

```text
/plugin marketplace add adityasasidhar/browsercontrol
/plugin install browsercontrol@browsercontrol
```

**OpenCode 2** (installs the local MCP server and the BrowserControl skill):

```bash
opencode plugin add github:adityasasidhar/browsercontrol
```

**VS Code or Cursor:** one click.

<a href="https://insiders.vscode.dev/redirect/mcp/install?name=browsercontrol&amp;config=%7B%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22browsercontrol%22%5D%7D"><img src="https://img.shields.io/badge/VS_Code-Install-0098FF?style=flat-square&logo=visualstudiocode&logoColor=white" alt="Install in VS Code"></a>
<a href="https://cursor.com/en/install-mcp?name=browsercontrol&amp;config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJicm93c2VyY29udHJvbCJdfQ%3D%3D"><img src="https://img.shields.io/badge/Cursor-Install-000000?style=flat-square&logo=cursor&logoColor=white" alt="Install in Cursor"></a>

**Anything else:** add this to your client's MCP config.

```json
{
  "mcpServers": {
    "browsercontrol": {
      "command": "uvx",
      "args": ["browsercontrol"]
    }
  }
}
```

Restart your client and you're done. Setup for Claude Desktop, Gemini CLI, Zed, OpenCode, and others is in the [client guide](https://adityasasidhar.github.io/browsercontrol/guide/clients).

## What your agent can do

| | |
| --- | --- |
| **Browse** | Open pages, click, type, scroll, hover, drag, and press keys. `find("Checkout")` searches the whole page, not just what's visible. |
| **Batch** | `act([...])` runs several steps in one call and returns one screenshot, which saves time and tokens. |
| **Fill forms** | Pick from dropdowns, tick checkboxes, and upload files. |
| **Read and extract** | Get a page as Markdown, pull out tables and links, or extract fields into JSON. |
| **Use tabs and sessions** | Work across several tabs, or open isolated sessions side by side, each with its own cookies. |
| **Debug** | Read console logs, page errors, and network requests with their headers and bodies. Export a HAR file. |
| **Test edge cases** | Fake or block API responses, slow the network, go offline, and emulate phones, locations, timezones, and dark mode. |
| **Record** | Save Playwright traces, and turn what the agent did into a runnable Playwright test. |

See [all 39 tools](https://adityasasidhar.github.io/browsercontrol/reference/), with every parameter.

## Tools

39 tools, one per family of actions. Each tool's arguments pick the variant, as in `tabs(action="new")` or `click(id, count=2)`.

| Family | Tools |
| --- | --- |
| Navigation | `navigate`, `scroll`, `find` |
| Interaction | `click`, `type_text`, `press_key`, `hover`, `drag`, `act` |
| Waiting and dialogs | `wait_for`, `handle_dialog`, `list_downloads` |
| Assertions | `verify` |
| Forms | `select_option`, `check_checkbox`, `upload_file` |
| Content | `screenshot`, `get_page_content`, `run_javascript`, `save_pdf`, `set_response_mode` |
| Extraction | `extract` |
| Tabs | `tabs` |
| Sessions | `session`, `connect` |
| DevTools | `get_console_logs`, `get_network_requests`, `get_page_performance`, `inspect_element`, `cookies`, `storage` |
| Network | `mock_route`, `wait_for_response`, `get_request_details`, `export_har` |
| Emulation | `emulate`, `list_devices` |
| Recording | `recording`, `export_test` |

## Common setups

**Run it hidden.** The browser opens a visible window by default. To run it headless (servers, CI), set `BROWSER_HEADLESS`:

```json
"browsercontrol": {
  "command": "uvx",
  "args": ["browsercontrol"],
  "env": { "BROWSER_HEADLESS": "true" }
}
```

**Use Firefox.** Add `"BROWSER_ENGINE": "firefox"` to your MCP server's `env`, or launch with `uvx browsercontrol --browser firefox`. BrowserControl downloads Playwright's Firefox on first use and keeps its profile in `~/.browsercontrol/user_data-firefox`. Chromium is the default.

**Use your own Chrome.** With the default Chromium engine (not Firefox), start Chrome with `--remote-debugging-port=9222`, then ask the agent to connect to it. It opens its own tab and leaves yours alone. [How to set it up](https://adityasasidhar.github.io/browsercontrol/recipes/your-chrome).

**Use your own Firefox.** Load the BrowserControl extension into Firefox from this repository (it's coming to addons.mozilla.org), ask the agent to connect to Firefox, type the pairing code it shows into the extension, then choose **Share this tab** on the tab it should use. The agent sees and acts only in the tabs you share, with the core tools: navigating, finding, clicking, typing, forms, waiting, batched steps with `act`, and reading the page. [How to set it up](https://adityasasidhar.github.io/browsercontrol/recipes/your-firefox).

**Share one browser between clients.** Run it as an HTTP server, and point your clients at `http://127.0.0.1:8000/mcp`:

```bash
uvx browsercontrol --transport http
BROWSER_AUTH_TOKENS="alice:$(openssl rand -hex 32),bob:$(openssl rand -hex 32)" \
  uvx browsercontrol --transport http --isolate-clients   # a separate session for each client
```

Isolation needs a token per client: clients on the current MCP protocol are told apart by their named token in `BROWSER_AUTH_TOKENS`.

**Limit where it can go.** Allow only certain sites with `BROWSER_ALLOWED_DOMAINS` (comma-separated; subdomains included). Navigation tools refuse anything else, and always refuse `javascript:`, `file:`, `data:`, and `chrome:` URLs unless `BROWSER_ALLOW_UNSAFE_SCHEMES=true`:

```json
"env": { "BROWSER_ALLOWED_DOMAINS": "example.com,docs.python.org" }
```

**Protect the HTTP server.** Set `BROWSER_AUTH_TOKEN` and the server rejects requests without `Authorization: Bearer <token>`:

```bash
BROWSER_AUTH_TOKEN="$(openssl rand -hex 32)" uvx browsercontrol --transport http
```

**Spend fewer tokens.** Screenshots are most of an agent's token bill, so they're sent 1024 pixels wide, as WebP, by default. To spend less, offer only the everyday tools, or have the agent call `set_response_mode("diff")` to get a screenshot only when the page changes:

```json
"env": { "BROWSER_TOOLSETS": "core" }
```

To keep every tool but list only the everyday ones, set `BROWSER_TOOL_LOADING` to `on-demand`: the agent searches for the others when it needs them.

For full-size, lossless screenshots instead, set `BROWSER_IMAGE_MAX_WIDTH` to `0` and `BROWSER_IMAGE_FORMAT` to `png`.

Every setting is listed in [Configuration](https://adityasasidhar.github.io/browsercontrol/reference/configuration).

## Good to know

- **It runs locally.** The browser runs on your machine. Nothing goes through a BrowserControl server.
- **Logins are kept.** Profiles in `~/.browsercontrol` keep you signed in between runs.
- **It's built for vision models.** By default, actions return an image. That gives the agent the full picture, but uses more tokens than text-only tools; `set_response_mode` turns images down or off. See [how it compares](https://adityasasidhar.github.io/browsercontrol/concepts/comparison) to other approaches.
- **The HTTP mode has no authentication unless you set `BROWSER_AUTH_TOKEN`.** Keep it on `127.0.0.1` unless you set a token or put something in front of it.
- **Something not working?** Check [Troubleshooting](https://adityasasidhar.github.io/browsercontrol/help/troubleshooting), or [open an issue](https://github.com/adityasasidhar/browsercontrol/issues).

## For agents

The docs are built to be read by agents too: [`llms.txt`](https://adityasasidhar.github.io/browsercontrol/llms.txt) indexes every page, [`llms-full.txt`](https://adityasasidhar.github.io/browsercontrol/llms-full.txt) has all of it in one file, and [`tools.json`](https://adityasasidhar.github.io/browsercontrol/tools.json) lists every tool with its parameters. Any docs page is also available as Markdown by adding `.md` to its address.

## Contributing

Bug reports, fixes, and new tools are welcome.

```bash
git clone https://github.com/adityasasidhar/browsercontrol && cd browsercontrol
uv sync && uv run playwright install chromium
uv run pytest
```

The [contributing guide](https://adityasasidhar.github.io/browsercontrol/project/contributing) covers the checks, adding a tool, and working on the docs. Please also read [CONTRIBUTING.md](https://github.com/adityasasidhar/browsercontrol/blob/main/CONTRIBUTING.md).

## License

[MIT](https://github.com/adityasasidhar/browsercontrol/blob/main/LICENSE)
