# Package Tracker: DHL, FedEx, UPS & 17TRACK inside Claude

Track packages without leaving Claude. Paste one tracking number or a whole list, and the plugin returns the current status, estimated delivery, last scan and full checkpoint history for **DHL, UPS, Aramex, Amazon Shipping, GOFO, SPX Express, ten Pakistani couriers (TCS, Leopards, M&P and others) and more than 1,000 other carriers through 17TRACK** (FedEx, China Post, YunExpress, Cainiao, 4PX, Yanwen, Royal Mail, Australia Post and others). It also tracks **Maersk ocean containers** by container, bill of lading or booking number, and finds **USPS, UPS and FedEx locations** near a US ZIP code.

It works in Claude chat, in Cowork and in Claude Code, and the same repository also installs as a native plugin in OpenAI Codex, Gemini CLI, GitHub Copilot, Grok, Cursor, Hermes Agent and OpenCode, with the skills usable in many more agents (see [Other AI agents](#other-ai-agents-codex-gemini-cli-copilot-and-more)). There are no carrier developer accounts to apply for and no API keys to paste. Lookups run as pay-per-record Apify Actors on your own Apify account, and you are only charged for records that come back with data.

**The author of this plugin is paid when you use it.** The plugin is free, but every lookup runs a paid Actor (a hosted tool) that this plugin's author publishes on Apify Store. The author is FuelMyAgent; the Store shows the publisher as Muhammad Afzal, user `muhammadafzal`. The author is paid for every run, and each run is billed to your own Apify account at the prices under [Pricing](#pricing).

## What you can ask

- "Track 1Z999AA10123456784 and tell me when it arrives."
- "Where is my package? The number is 7777777770."
- "Here are 60 tracking numbers from my Shopify export. Which ones are late?"
- "Track this AliExpress order: YT2534100012345678."
- "Track TBA335250058574, it shipped with Amazon from a Shopify store."
- "Check these 300 SPX numbers from my Shopee shop and list the failed deliveries."
- "Where is container MSKU0078257 and when does it arrive?"
- "Track Aramex shipment 49865284416."
- "Track these Leopards and TCS parcels and tell me which ones were returned."
- "Check these Aramex Australia labels and list the ones not delivered yet."
- "Give me the full scan history for this UPS package."
- "Find the five nearest UPS drop-off points to ZIP 60601."
- "What will it cost to track 200 DHL numbers?"
- "Draft a reply to this customer whose FedEx parcel shows a delivery exception."

Claude detects the carrier from the number format, picks the right tracker, waits for the result and shows a table. Numbers the carrier cannot find are listed with the reason instead of being dropped.

## Carriers covered

| Carrier | Tracker used | Numbers per run | What you get |
|---|---|---|---|
| DHL Express, DHL Parcel, DHL eCommerce, DHL Global Forwarding | DHL Package Tracking Scraper | 10 | status, product, ETA, origin, destination, current location, full checkpoint list |
| FedEx numbers of 12 or 15 digits, or starting with 96 | 17TRACK Package Tracking Scraper | 10 | status, time and place of the last scan, origin and destination country, and the earlier scans 17TRACK has |
| UPS (1Z numbers, InfoNotice) | UPS Package Tracking Scraper | 25 | status, ship date, service, destination, estimated delivery, dated scan history, delivered-to and received-by |
| FedEx International Connect (`KOT…`, `PRO…`) | Multi-Carrier Package Tracking | 25 | normalized status, service, destination country, delivery time, dated scan events |
| Amazon Shipping and Amazon Multi-Channel Fulfillment (TBA, TBC, TBM, UK numbers) | Amazon Shipping Tracking Scraper | 200 | status, expected and actual delivery time, shipper, last-mile carrier, last location, scan history (45 days) |
| GOFO and GOFO Express (GOFO bought Cirro's parcel business) | GOFO Tracking Scraper | 1,000 | status, delivery time, estimated delivery, transit days, last scan, full scan history |
| SPX Express / Shopee Express (Philippines, Malaysia, Indonesia, Vietnam, Singapore, Brazil) | SPX Tracking Scraper | 500 | status, delivery time, transit days, failed-attempt count and reason, hub events in English |
| Maersk containers, bills of lading and bookings | Maersk Container Tracking | 100 | latest event, vessel and voyage, next planned event, route, arrival date (ETA), every container on a B/L |
| Aramex shipments (AWB numbers) outside Australia and New Zealand | Aramex Tracking Scraper | 1,000 | status, delivery time, last scan, origin and destination, pieces and weight, full scan history |
| Aramex Australia and Aramex New Zealand labels (formerly Fastway) | Aramex Australia & NZ Tracking Scraper | 1,000 | status, delivery time, depots, Aramex's delivery estimate, calling cards, full scan history |
| TCS, Leopards, M&P, Trax, Blue-Ex, PostEx, Call Courier, Pakistan Post, DEX (Daraz), Speedaf | Pakistan Courier Tracking | 500 | courier, status, delivery time, origin and destination, scan history in Pakistan time |
| China Post, YunExpress, Cainiao, 4PX, Yanwen, Royal Mail, La Poste, Correos, PostNL, Australia Post, Canada Post, Japan Post, J&T and 1,000+ more | 17TRACK Package Tracking Scraper | 10 | status, lifecycle category, carriers on the route, origin and destination country, ETA, checkpoints, in 9 languages |

The plugin also includes a location finder: Shipping Location Finder lists USPS, UPS and FedEx counters and drop-off points near a five-digit US ZIP code, with address, distance, hours and the carrier's page (up to 200 locations per search).

Not supported: USPS tracking numbers (USPS turns automated lookups away; see [the question on USPS](#frequently-asked-questions)), FedEx door tags (open those on fedex.com), orders bought on Amazon itself (Amazon shows those only in Your Orders after sign-in; the Amazon tracker covers Amazon Shipping and Multi-Channel Fulfillment parcels sent by other stores), SPX Thailand and Taiwan, Daewoo FastEx and other Pakistani couriers not listed above, carrier locations outside the United States, ocean carriers other than Maersk, proof-of-delivery images and signatures, label creation, rates, pickups and claims.

## How to set it up

1. Install the plugin. In Claude Code (2.1.292 or newer), one command adds the FuelMyAgent marketplace and installs it:

   ```bash
   claude plugin install trackbuddy-parcel-tracker --marketplace FuelMyAgent/fuelmyagent
   ```

   On an older version, run `claude plugin marketplace add FuelMyAgent/fuelmyagent`, then `claude plugin install trackbuddy-parcel-tracker@fuelmyagent`. Claude Code downloads plugins with Git, so Git must be installed.

   If you installed the plugin earlier from this repository, remove that copy first so it does not load twice; the [changelog](CHANGELOG.md) has the command.

   In the Claude app (chat and Cowork), [open the plugin in Claude](https://claude.ai/customize/plugins/new?marketplace=FuelMyAgent%2Ffuelmyagent&plugin=trackbuddy-parcel-tracker). The **Add marketplace** window comes up with the address filled in: press **Sync**, then **Add** on the plugin. To do it by hand, open **Customize > Plugins**, choose **Add > Add marketplace > Add from a repository** and enter `FuelMyAgent/fuelmyagent`, then choose the plugin and press **Add**.
2. Connect Apify. In Claude Code the plugin brings its own **package-tracking** server; connect it with `/mcp` as described below this list. In the Claude app (chat and Cowork), add the FuelMyAgent connector once: open **Customize > Connectors**, choose **Add custom connector**, name it `FuelMyAgent` and paste `https://mcp.apify.com/?tools=call-actor,fetch-actor-details`. On a Team or Enterprise plan, an owner adds it once for the organization in **Organization settings > Connectors**, and each member then presses **Connect**. That one connector serves every FuelMyAgent plugin, and Apify's own connector can stay on beside it. Both are Apify's official MCP server (`mcp.apify.com`): the plugin's server is limited to its 13 Actors (twelve trackers and the location finder). The FuelMyAgent connector has no such limit: it can start any Actor on Apify, and the plugin's skills tell your AI to use only FuelMyAgent's. A browser window opens for you to sign in or create a free Apify account. Free accounts include monthly usage credit, so you can try the tracker without adding a card. Claude may note that the server is not a separately registered directory connector; that is expected, because it is Apify's hosted server rather than one FuelMyAgent runs. If the plugin's page in Claude shows an Apify connector under **Connectors**, its **Connect** button may lead to Apify's general connector, which cannot start these Actors: add the FuelMyAgent connector as described above.

   In the browser, click your account on the page **Sign in with Apify**, then **Allow access** on the next page. Both pages ask for full access to your Apify account. This access goes to your AI app, not to FuelMyAgent, and you can remove it at any time in Apify, under **Settings > API & Integrations**. With Claude Code, the second page has an orange notice that Apify has not verified the application. It is about Claude Code, not about this plugin.
3. Ask Claude to track a number.

Upgrading from 1.0: version 1.1 adds four trackers to the connector. Later versions add the Aramex and Pakistan trackers and the location finder. If a tracker is missing in Claude Code, reconnect **package-tracking** with `/mcp`. Through the FuelMyAgent connector every tracker is there.

In Claude Code, connect the server with `/mcp`: choose **package-tracking**, then **Authenticate**. Before the sign-in, `/mcp` can show "couldn't load tools" beside it; that is normal. `/trackbuddy-parcel-tracker:track <numbers>` runs a lookup directly.

## Other AI agents: Codex, Gemini CLI, Copilot and more

The skills and the **package-tracking** server are the same in every app; only the manifest each app reads differs. Every app signs you in to Apify in the browser, and lookups are billed to your own Apify account exactly as in Claude.

| App | Install | What loads |
|---|---|---|
| Claude (chat, Cowork, Claude Code) | [How to set it up](#how-to-set-it-up) | skills, commands, tracking-auditor agent, package-tracking server |
| OpenAI Codex (CLI and app) | [OpenAI Codex](#openai-codex) | skills, package-tracking server |
| Gemini CLI (and Qwen Code) | [Gemini CLI](#gemini-cli) | skills, commands, tracking-auditor subagent, package-tracking server |
| GitHub Copilot CLI and VS Code | [GitHub Copilot](#github-copilot-cli-and-vs-code) | skills, commands, tracking-auditor agent, package-tracking server |
| Grok Build | [Grok Build](#grok-build) | skills, commands, tracking-auditor agent, package-tracking server |
| Cursor and Grok Bot | [Grok Bot and Cursor](#grok-bot-and-cursor) | skills, commands, tracking-auditor agent, package-tracking server |
| Hermes Agent | [Hermes Agent](#hermes-agent) | skills, package-tracking server |
| OpenCode | [OpenCode](#opencode) | skills, commands, tracking-auditor subagent, package-tracking server |
| Antigravity, Kiro, Devin, Factory Droid, Augment, Junie, Mistral Vibe | [More agents](#more-agents) | skills and package-tracking server, plus commands and agent where the app supports them |
| Any other agent with skills support | [More agents](#more-agents) | skills, plus the server URL added by hand |

Checked on 2026-11-16: the plugin installs, and its skills and server load, in Codex 0.167, Gemini CLI 0.68.0, GitHub Copilot CLI 1.0.112 and OpenCode 1.18.27, and it passes the plugin validators of Claude Code, Gemini CLI, Grok Build and Hermes Agent. Apify sign-in and a live lookup were not repeated in those apps. The apps under [More agents](#more-agents) follow each app's published plugin format but were not installed.

### OpenAI Codex

Needs Codex CLI 0.142 or newer (`codex update`). The Codex app uses the same settings, so the plugin appears there too.

```bash
codex plugin marketplace add FuelMyAgent/fuelmyagent
```

```bash
codex plugin add trackbuddy-parcel-tracker@fuelmyagent
```

```bash
codex mcp login package-tracking
```

The last command opens Apify's sign-in page in your browser. Ask Codex to track a number. You can also call a skill by name, for example `$track-package`. Codex loads the skills and the package-tracking server, but not the plugin's commands or the tracking-auditor agent, so ask for a bulk report in plain words there.

### Gemini CLI

```bash
gemini extensions install https://github.com/FuelMyAgent/trackbuddy-parcel-tracker
```

When Gemini CLI first connects to the package-tracking server it opens Apify's sign-in page in your browser; if it does not, run `/mcp auth package-tracking` inside Gemini CLI. The extension adds the skills, the `/track` and `/track-report` commands and the tracking-auditor subagent. Update it later with `gemini extensions update trackbuddy-parcel-tracker`.

Qwen Code installs the same extension: `qwen extensions install FuelMyAgent/trackbuddy-parcel-tracker:trackbuddy-parcel-tracker`.

### GitHub Copilot CLI and VS Code

```bash
copilot plugin marketplace add FuelMyAgent/fuelmyagent
```

```bash
copilot plugin install trackbuddy-parcel-tracker@fuelmyagent
```

In a Copilot CLI session, run `/mcp auth package-tracking` to sign in to Apify. The plugin adds the skills, the `/track` and `/track-report` commands, the tracking-auditor agent and the package-tracking server.

In VS Code, turn on the `chat.plugins.enabled` setting, run **Chat: Install Plugin from Source** from the Command Palette and enter `FuelMyAgent/trackbuddy-parcel-tracker`.

### Grok Build

```bash
grok plugin install FuelMyAgent/trackbuddy-parcel-tracker --trust
```

`--trust` confirms that you trust the plugin; without it, Grok installs nothing. Then open `/mcps`, select **package-tracking** and press `i` to sign in to Apify. Ask Grok to track a number.

### Grok Bot and Cursor

Marketplace listing is pending. Once listed, add the plugin from the marketplace and sign in to Apify when the tracking server asks.

On grok.com you can use the trackers today without the skills: open Connectors, add a custom connector and paste the tracking server URL below.

### Hermes Agent

Needs Hermes 0.21.6 or newer, which loads Agent Plugins packages (a root `plugin.json`).

```bash
hermes plugins install trackbuddy-parcel-tracker --enable
```

The package declares the tracking server, but Hermes signs in to a remote server only when your own configuration asks for it. Register the server under the same name with browser sign-in, so Hermes uses your Apify account for it. Run this in a terminal, not from a script, because Hermes starts the sign-in only when it can talk to you:

```bash
hermes mcp add package-tracking --auth oauth --url "https://mcp.apify.com/?tools=muhammadafzal/17track-package-tracking-scraper,muhammadafzal/dhl-package-tracking-scraper,muhammadafzal/fedex-package-tracking-scraper,muhammadafzal/ups-package-tracking-scraper,muhammadafzal/multi-carrier-package-tracking,muhammadafzal/amazon-shipping-tracking-scraper,muhammadafzal/gofo-package-tracking-scraper,muhammadafzal/spx-express-package-tracking-scraper,muhammadafzal/maersk-container-tracking-scraper,muhammadafzal/aramex-tracking-scraper,muhammadafzal/aramex-australia-nz-tracking-scraper,muhammadafzal/pakistan-courier-tracking,muhammadafzal/shipping-location-finder"
```

Hermes opens Apify's consent page in your browser. After you allow access it lists the tools (the 13 Actors plus the run, dataset and record tools); press Enter to enable them all. `hermes mcp test package-tracking` confirms the connection, and `hermes mcp login package-tracking` signs in again later if the access is ever revoked.

Every lookup is a paid Actor run on your Apify account, so the package marks the server `untrusted`: Hermes asks before each tracking call and refuses them in unattended runs. Your own server entry replaces the package's entry, including that setting; add `trust: untrusted` under `mcp_servers.package-tracking` in `~/.hermes/config.yaml` to keep the prompts.

Installing by name gives you the version reviewed for the Hermes catalog. From version 1.3.6, its skills start only when you name this plugin or FuelMyAgent, or have already chosen it for the task.

### OpenCode

OpenCode has no plugin bundle, so the skills, the server and the extras are added separately:

```bash
npx skills add FuelMyAgent/trackbuddy-parcel-tracker -a opencode -g
```

```bash
opencode mcp add package-tracking --url "https://mcp.apify.com/?tools=muhammadafzal/17track-package-tracking-scraper,muhammadafzal/dhl-package-tracking-scraper,muhammadafzal/fedex-package-tracking-scraper,muhammadafzal/ups-package-tracking-scraper,muhammadafzal/multi-carrier-package-tracking,muhammadafzal/amazon-shipping-tracking-scraper,muhammadafzal/gofo-package-tracking-scraper,muhammadafzal/spx-express-package-tracking-scraper,muhammadafzal/maersk-container-tracking-scraper,muhammadafzal/aramex-tracking-scraper,muhammadafzal/aramex-australia-nz-tracking-scraper,muhammadafzal/pakistan-courier-tracking,muhammadafzal/shipping-location-finder"
```

```bash
opencode mcp auth package-tracking
```

For the `/track` and `/track-report` commands and the tracking-auditor subagent, copy the `opencode/commands` and `opencode/agents` folders of this repository into `~/.config/opencode/`.

### More agents

| App | How to install |
|---|---|
| Google Antigravity | `agy plugin install https://github.com/FuelMyAgent/trackbuddy-parcel-tracker` |
| Kiro | Powers panel, **Add Custom Power**, **Import power from GitHub**, then `https://github.com/FuelMyAgent/trackbuddy-parcel-tracker` |
| Devin (formerly Windsurf) | `devin plugins install FuelMyAgent/trackbuddy-parcel-tracker` |
| Factory Droid | `droid plugin marketplace add FuelMyAgent/fuelmyagent`, then `droid plugin install trackbuddy-parcel-tracker@fuelmyagent --scope user` |
| Augment (Auggie CLI) | `auggie plugin marketplace add FuelMyAgent/fuelmyagent`, then enable the plugin in `/plugins` |
| JetBrains Junie CLI | `/extensions marketplace add FuelMyAgent/trackbuddy-parcel-tracker`, then `/extensions install trackbuddy-parcel-tracker` |
| Mistral Vibe | clone this repository into `~/.vibe/plugins/trackbuddy-parcel-tracker`, run `/reload-plugins`, then `/mcp login package-tracking` |
| Cline, Kilo Code, Amp, Goose and other agents that read Agent Skills | `npx skills add FuelMyAgent/trackbuddy-parcel-tracker` installs the skills; then add the server URL below as a remote MCP server with OAuth in that app |

### Tracking server URL

Any MCP client can use the trackers directly by adding this URL as a remote (streamable HTTP) server with OAuth:

```
https://mcp.apify.com/?tools=muhammadafzal/17track-package-tracking-scraper,muhammadafzal/dhl-package-tracking-scraper,muhammadafzal/fedex-package-tracking-scraper,muhammadafzal/ups-package-tracking-scraper,muhammadafzal/multi-carrier-package-tracking,muhammadafzal/amazon-shipping-tracking-scraper,muhammadafzal/gofo-package-tracking-scraper,muhammadafzal/spx-express-package-tracking-scraper,muhammadafzal/maersk-container-tracking-scraper,muhammadafzal/aramex-tracking-scraper,muhammadafzal/aramex-australia-nz-tracking-scraper,muhammadafzal/pakistan-courier-tracking,muhammadafzal/shipping-location-finder
```

## n8n workflow templates

Two ready-made n8n workflows use the same tracking Actors: a form that tracks one package, and a daily Google Sheets check that emails delivery exceptions. Import the JSON files from the [n8n folder](n8n/README.md); they need the Apify node for n8n and your own Apify account.

## Pricing

The plugin itself is free. Each tracked record is billed by Apify on your account at the Actor's pay-per-event price. Prices below are the Apify Store prices on the FREE tier as of 2026-12-24. Paid Apify plans get a discount on every tracker except 17TRACK, which costs the same on all plans, and blocked or not-found numbers are never charged as records. A run costs its start fee even when it finds nothing.

| Tracker | Per tracked record | Per run start | 10 records cost |
|---|---|---|---|
| DHL | USD 0.020 | USD 0.00005 | USD 0.20 |
| UPS | USD 0.030 | USD 0.005 | USD 0.305 |
| 17TRACK (FedEx, China Post, YunExpress and others) | USD 0.012 | USD 0.005 | USD 0.125 |
| Multi-carrier (FedEx International Connect) | USD 0.040 | USD 0.005 | USD 0.405 |
| Amazon Shipping | USD 0.015 | USD 0.005 | USD 0.155 |
| GOFO | USD 0.010 | USD 0.005 | USD 0.105 |
| SPX Express | USD 0.005 | USD 0.005 | USD 0.055 |
| Maersk containers | USD 0.008 | USD 0.005 | USD 0.085 |
| Aramex | USD 0.010 | USD 0.005 | USD 0.105 |
| Aramex Australia and New Zealand | USD 0.010 | USD 0.005 | USD 0.105 |
| Pakistan couriers (TCS, Leopards, M&P and others) | USD 0.003 | USD 0.005 | USD 0.035 |
| Shipping locations (USPS, UPS, FedEx near a US ZIP code) | USD 0.065442 per location | USD 0.006251 | USD 0.66 |

Before any batch over 10 numbers, Claude tells you the estimated cost and asks before running. Ask "what will it cost to track these" to get an estimate without running anything. A location search is priced per location returned, so Claude asks for five locations unless you want more. Before the first location search in a chat, Claude tells you it runs the plugin author's paid Actor on your Apify account, gives the estimate (about USD 0.33 for five locations) and waits for your yes; asking "where is the nearest post office" does not start a paid search on its own.

## Data and privacy

- Tracking numbers and ZIP codes you give Claude are sent to Apify's hosted MCP server (`mcp.apify.com`), which runs the Actor on your Apify account. The Actor queries the carrier's public tracking or location page.
- Results are stored in your Apify account's datasets for your plan's retention period, where you can download them as CSV, Excel or JSON. The plugin stores nothing itself and sends nothing to any other service.
- Tracking records can include delivery addresses and recipient names shown on the carrier's public page. Treat them as personal data.
- You authorize Apify through OAuth in your app's connector or MCP settings. The plugin itself holds no Apify account details.
- Full policy: https://fuelmyagent.com/privacy#package-tracker. Terms: https://fuelmyagent.com/terms#plugins. Support: https://fuelmyagent.com/support#package-tracker

## Frequently asked questions

**Do I need a FedEx, UPS or DHL developer account?** No. The trackers read the same public tracking pages you would open in a browser, and the plugin never asks for carrier API keys.

**How many numbers can I track at once?** Per run: 10 for DHL and 17TRACK (FedEx included), 25 for UPS and the multi-carrier tracker, 100 for Maersk, 200 for Amazon Shipping, 500 for SPX Express and the Pakistan couriers, and 1,000 for GOFO and both Aramex trackers. Claude splits longer lists into several runs automatically and merges the results.

**What happens with a number that is not found?** It costs nothing as a record and appears in the results table with the carrier's message, for example "no tracking information" or "label created, not yet scanned". New labels can take 24 to 48 hours to show scans.

**Can I track FedEx?** Yes, through 17TRACK, for USD 0.012 per package. FedEx refuses almost every automated lookup on its own tracking page at the moment, so the plugin does not use the separate FedEx tracker, even though it is still in the connection. We tested both on 24 December 2026: 17TRACK returned a real delivered FedEx parcel in six lookups out of six, and the FedEx tracker answered one lookup out of 13. You get the status, the last scan with time and place, and the origin and destination country, but not the FedEx service name or the ship date. If 17TRACK does not find a number, Claude gives you the link to FedEx's own page.

**Can I track USPS?** Not dependably. USPS turns automated lookups away on its own tracking page, and 17TRACK refuses most USPS numbers: on 28 December 2026 it showed 2 of the 12 we tried. So Claude does not look a USPS number up. It gives you the link to USPS's own free tracking page with the number filled in. If you still want a try on 17TRACK, ask for it: it costs the USD 0.005 start fee, plus USD 0.012 for each number it shows.

**Can I track an Amazon package?** Yes, when it was shipped with Amazon Shipping or Amazon Multi-Channel Fulfillment by another store (TBA numbers in the US, UK numbers in the United Kingdom). Amazon keeps scan history for 45 days. Orders you placed on Amazon itself are only visible in Your Orders, so those come back as not found, at no charge.

**Can I track a Shopee order?** Yes, if it ships with SPX Express in the Philippines, Malaysia, Indonesia, Vietnam, Singapore or Brazil. Use the SPX tracking number with its country prefix (for example `SPXID…` or `PH…`), not the Shopee order ID.

**Can I track Aramex?** Yes. Aramex shipment (AWB) numbers, usually 10 or 11 digits, go to the Aramex tracker. Aramex Australia and Aramex New Zealand labels (`MP…`, `MS…`, `MX…`, and older Fastway labels) are tracked on separate sites and go to the Aramex Australia & NZ tracker. Tell Claude the carrier when a number is only digits, because DHL uses 10-digit numbers too.

**Can I track TCS, Leopards or Pakistan Post?** Yes, together with M&P, Trax, Blue-Ex, PostEx, Call Courier, DEX (Daraz Express) and Speedaf. Give the consignment (CN) number and name the courier or say it is a Pakistani parcel; the tracker then works out the courier from the number. TCS and PostEx remove parcels from public tracking some months after delivery, so older numbers come back as not found, at no charge.

**Can it find a post office or drop-off point near me?** Yes, in the United States. Give a five-digit ZIP code and Claude lists the nearest USPS, UPS or FedEx locations with address, distance, hours and a link to the carrier's page. Each location returned costs about USD 0.065, so Claude returns five unless you ask for more, and it shows the cost and waits for your yes before the first search. The carriers' own location finders on their websites are free. FedEx rows carry no opening hours, and holiday closures are not included.

**Can I track a shipping container?** Yes, for cargo carried by Maersk: give the container number (4 letters and 7 digits), the bill of lading number or the booking number. You get the latest event, the vessel, the next planned move and the estimated arrival date. Other ocean lines are not covered.

**Can it track AliExpress, Temu or Shein orders?** Yes. Those parcels travel on carriers such as YunExpress, Cainiao, 4PX, Yanwen and China Post, all covered by 17TRACK. Use the tracking number from the order page, not the order number.

**Is this an official carrier tool?** No. This plugin and the Actors are independent and not affiliated with DHL, FedEx, UPS, USPS, Amazon, GOFO, SPX Express, Shopee, Maersk, Aramex, 17TRACK or any of the Pakistani couriers. Status wording comes from the carriers.

**Can I schedule a daily check?** In Claude Code or Cowork, ask the tracking auditor agent to run your list and report exceptions. For unattended schedules, create an Apify schedule for the Actor in Apify Console.

## Skills and commands in this plugin

- **track-package**: single or mixed-carrier lookups with automatic carrier detection.
- **track-container**: Maersk containers, bills of lading and bookings, with vessel, next planned event and arrival date.
- **bulk-tracking-report**: paste a list or a CSV column, get a status table, exceptions first, plus a downloadable CSV.
- **delivery-exceptions**: triage delayed, failed, returned and held shipments and draft customer replies.
- **find-shipping-location**: USPS, UPS and FedEx counters and drop-off points near a US ZIP code, with address, distance and hours.
- **tracking-cost-estimate**: estimate the Apify cost of a batch before running it.
- **/trackbuddy-parcel-tracker:track** and **/trackbuddy-parcel-tracker:track-report** commands (Claude Code, Cowork, Gemini CLI, Copilot, Grok Build, OpenCode).
- **tracking-auditor** agent (Claude Code, Cowork, Gemini CLI, Copilot, Grok Build, OpenCode): runs a list and writes an exceptions report.

Codex and Hermes Agent load the skills and the package-tracking server only; there, ask for a bulk report in plain words. In Codex the skills can also be called by name, for example `$track-package`.

## Source and support

Source: https://github.com/FuelMyAgent/trackbuddy-parcel-tracker. Changes in each version: [CHANGELOG.md](CHANGELOG.md). Issues and feature requests: https://github.com/FuelMyAgent/trackbuddy-parcel-tracker/issues. All the Actors are published on Apify Store by this plugin's author, under the `muhammadafzal` account.

Last verified: 2026-12-28 for USPS and the multi-carrier tracker, 2026-12-24 for Actor prices and the FedEx route, and 2026-12-11 for the other limits and fields, against the live Apify listings. Host apps were last checked on 2026-11-16: live lookups tested in Claude and Hermes Agent 0.23.1; install and loading checked in Codex 0.167, Gemini CLI 0.68.0, GitHub Copilot CLI 1.0.112 and OpenCode 1.18.27; Grok Build's plugin validator passes.
