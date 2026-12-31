# Finance & Markets Data: Quotes, Economy, Funds and 13F Holdings

Look up market and economic data from your AI agent. Ask for a stock, ETF, index or crypto price and get it with its own time, currency and 52-week range. Pull price history for a chart or a spreadsheet, check US inflation, unemployment and interest rates, compare countries with IMF figures and projections, look up fund ratings, see what a large manager reported in its 13F filing, and read recent headlines and published ideas in one short brief. The plugin covers **Yahoo Finance**, **Phemex**, **FRED**, the **IMF World Economic Outlook**, **Morningstar**, **SEC Form 13F** filings, **Seeking Alpha**, **MarketWatch** and **TradingView** ideas.

It works in Claude (chat, Cowork and Claude Code) and is packaged as a native plugin for OpenAI Codex, Gemini CLI, GitHub Copilot, Grok, Cursor, Hermes Agent and OpenCode, with the skills usable in many more agents (see [Other AI agents](#other-ai-agents-codex-gemini-cli-copilot-and-more)). There are no developer accounts or data API keys to set up. Lookups run as pay-per-result Apify Actors on your own Apify account, and you only pay for results that come back plus a start fee per run.

The Actors are published on Apify Store by the plugin's author (FuelMyAgent; the Store lists the publisher as Muhammad Afzal, user `muhammadafzal`), who is paid when they run. Before the first paid run in a conversation, the agent names the Actor, shows the estimated cost and waits for your yes. You can also read every source by hand on its own site, without Apify.

## Data only: no advice and no trading

This plugin **shows data**. It gives no investment advice, no buy, sell or hold calls, no price targets, no signals and no forecasts of its own. It does not judge what suits you, and never asks about your finances or goals. It never places an order and never connects to a broker, exchange, bank or wallet.

- **Every quote shows its own time, its currency and when it was fetched**, and says that it may be delayed. Do not use it for order execution.
- **Economic figures** show their unit, period, source and update time. IMF projections are marked as the IMF's projections.
- **13F data is old by design.** A filing shows positions at a quarter end and is filed weeks later. It covers only Section 13(f) securities, with no short positions, trades or other holdings.
- **Articles, ideas and ratings are their author's view.** The agent names the source and links to it.

For a personal decision, talk to a licensed adviser.

## What you can ask

- "What is Apple trading at, and how far is that from its 52-week high?" / "S&P 500 level."
- "Weekly price history of TSLA for the past year as a CSV." / "What is the ticker for Costco?"
- "Bitcoin price" / "Which Phemex USDT markets moved most today?" / "BTC and ETH funding rates."
- "What is US inflation over the last 12 months?" / "Latest unemployment rate and fed funds rate."
- "Compare IMF growth forecasts for the US, China, India and Germany."
- "What are the Morningstar star ratings of VTI and VOO?" (about USD 0.39)
- "What did Berkshire Hathaway report in its newest 13F?" / "What changed since the quarter before?"
- "What are people writing about Nvidia on Seeking Alpha?" / "Today's MarketWatch top stories."
- "Build a market brief for AAPL, MSFT, NVDA, AMZN and GOOGL."
- "What would a weekly brief cost?"

## Sources covered

Every source below is an Apify Actor published by FuelMyAgent under the `muhammadafzal` account. Prices are in [Pricing](#pricing).

| Need | Source | Actor | Skill |
|---|---|---|---|
| Latest price, day and 52-week range, price history, ticker search | Yahoo Finance | `yahoo-finance` | `market-quotes` |
| Crypto bid, ask, 24-hour change, turnover, funding rate, open interest | Phemex | `phemex-crypto-tickers-scraper` | `market-quotes` |
| US GDP, prices, jobs, interest and mortgage rates by series ID | FRED, Federal Reserve Bank of St. Louis | `fred-economic-data-scraper` | `economic-data` |
| Growth, inflation, debt, unemployment and current account by country and year, with projections | IMF World Economic Outlook | `imf-world-economic-outlook-scraper` | `economic-data` |
| Star and sustainability ratings of US ETFs and mutual funds ([fees, yield and assets are currently empty](#known-problem-with-morningstar)) | Morningstar | `morningstar-fund-etf-scraper` | `fund-research` |
| Reported holdings of institutional managers | SEC EDGAR, Form 13F | `sec-13f-holdings-scraper` | `institutional-holdings` |
| Articles by ticker, with public summary points | Seeking Alpha | `seeking-alpha-articles-scraper` | `market-news` |
| Market headlines from the public news feeds | MarketWatch | `marketwatch-scraper` | `market-news` |
| Traders' published chart ideas | TradingView | `tradingview-ideas-scraper` | `market-news` |

Not covered: company fundamentals, earnings, dividends, splits, analyst estimates and options; real-time or tick-level feeds and order books; filings other than 13F; "which funds hold this stock"; fund holdings and returns beyond one day; crypto exchanges other than Phemex; MarketWatch quotes and search, which the site blocks; and the full text of premium articles. The agent says so instead of guessing.

## How to set it up

1. Install the plugin. In Claude Code (2.1.292 or newer), one command adds the FuelMyAgent marketplace and installs it:

   ```bash
   claude plugin install finance-markets-data --marketplace FuelMyAgent/fuelmyagent
   ```

   On an older version, run `claude plugin marketplace add FuelMyAgent/fuelmyagent`, then `claude plugin install finance-markets-data@fuelmyagent`. Claude Code downloads plugins with Git, so Git must be installed.

   In the Claude app (chat and Cowork), [open the plugin in Claude](https://claude.ai/customize/plugins/new?marketplace=FuelMyAgent%2Ffuelmyagent&plugin=finance-markets-data). The **Add marketplace** window comes up with the address filled in: press **Sync**, then **Add** on the plugin. To do it by hand, open **Customize > Plugins**, choose **Add > Add marketplace > Add from a repository** and enter `FuelMyAgent/fuelmyagent`, then choose the plugin and press **Add**.
2. Connect Apify. In Claude Code the plugin brings its own **market-data** server; connect it with `/mcp` as described below this list. In the Claude app (chat and Cowork), add the FuelMyAgent connector once: open **Customize > Connectors**, choose **Add custom connector**, name it `FuelMyAgent` and paste `https://mcp.apify.com/?tools=call-actor,fetch-actor-details`. On a Team or Enterprise plan, an owner adds it once for the organization in **Organization settings > Connectors**, and each member then presses **Connect**. That one connector serves every FuelMyAgent plugin, and Apify's own connector can stay on beside it. Both are Apify's official MCP server (`mcp.apify.com`): the plugin's server is limited to its 9 Actors. The FuelMyAgent connector has no such limit: it can start any Actor on Apify, and the plugin's skills tell your AI to use only FuelMyAgent's. A browser window opens for you to sign in or create a free Apify account. Free accounts include monthly usage credit, so you can try it without adding a card. Claude may note that the server is not a separately registered directory connector; that is expected, because it is Apify's hosted server rather than one FuelMyAgent runs. If the plugin's page in Claude shows an Apify connector under **Connectors**, its **Connect** button may lead to Apify's general connector, which cannot start these Actors: add the FuelMyAgent connector as described above.

   In the browser, click your account on the page **Sign in with Apify**, then **Allow access** on the next page. Both pages ask for full access to your Apify account. This access goes to your AI app, not to FuelMyAgent, and you can remove it at any time in Apify, under **Settings > API & Integrations**. With Claude Code, the second page has an orange notice that Apify has not verified the application. It is about Claude Code, not about this plugin.
3. Ask for a quote, an economic figure, a fund rating, a manager's 13F holdings, market news or a market brief.

In Claude Code, connect the server with `/mcp`: choose **market-data**, then **Authenticate**. Before the sign-in, `/mcp` can show "couldn't load tools" beside it; that is normal. `/finance-markets-data:quote AAPL MSFT` runs a lookup directly.

## Other AI agents: Codex, Gemini CLI, Copilot and more

The skills and the **market-data** server are the same in every app; only the manifest each app reads differs. Every app signs you in to Apify in the browser, and lookups are billed to your own Apify account exactly as in Claude.

| App | Install | What loads |
|---|---|---|
| Claude (chat, Cowork, Claude Code) | [How to set it up](#how-to-set-it-up) | skills, commands, market-brief-writer agent, market-data server |
| OpenAI Codex (CLI and app) | [OpenAI Codex](#openai-codex) | skills, market-data server |
| Gemini CLI (and Qwen Code) | [Gemini CLI](#gemini-cli) | skills, commands, market-brief-writer subagent, market-data server |
| GitHub Copilot CLI and VS Code | [GitHub Copilot](#github-copilot-cli-and-vs-code) | skills, commands, market-brief-writer agent, market-data server |
| Grok Build | [Grok Build](#grok-build) | skills, commands, market-brief-writer agent, market-data server |
| Cursor and Grok Bot | [Grok Bot and Cursor](#grok-bot-and-cursor) | skills, commands, market-brief-writer agent, market-data server |
| Hermes Agent | [Hermes Agent](#hermes-agent) | skills, market-data server |
| OpenCode | [OpenCode](#opencode) | skills, commands, market-brief-writer subagent, market-data server |
| Antigravity, Kiro, Devin, Factory Droid, Augment, Junie, Mistral Vibe | [More agents](#more-agents) | skills and market-data server, plus commands and agent where the app supports them |
| Any other agent with skills support | [More agents](#more-agents) | skills, plus the server URL added by hand |

Version 1.0.1 passes the plugin validators of Claude Code 2.1.358 and Hermes Agent. The install commands on this page follow each app's published plugin format; none of them was tried with this plugin.

### OpenAI Codex

Needs Codex CLI 0.142 or newer (`codex update`). The Codex app uses the same settings, so the plugin appears there too.

```bash
codex plugin marketplace add FuelMyAgent/fuelmyagent
```

```bash
codex plugin add finance-markets-data@fuelmyagent
```

```bash
codex mcp login market-data
```

The last command opens Apify's sign-in page in your browser. You can also call a skill by name, for example `$market-quotes`. Codex loads the skills and the market-data server, but not the commands or the market-brief-writer agent, so ask for a market brief in plain words there.

### Gemini CLI

```bash
gemini extensions install https://github.com/FuelMyAgent/finance-markets-data
```

When Gemini CLI first connects to the market-data server it opens Apify's sign-in page in your browser; if it does not, run `/mcp auth market-data` inside Gemini CLI. The extension adds the skills, the `/quote`, `/economy`, `/fund-check`, `/holdings`, `/market-news-brief` and `/market-brief` commands and the market-brief-writer subagent. Update it later with `gemini extensions update finance-markets-data`.

Qwen Code installs the same extension: `qwen extensions install FuelMyAgent/finance-markets-data:finance-markets-data`.

### GitHub Copilot CLI and VS Code

```bash
copilot plugin marketplace add FuelMyAgent/fuelmyagent
```

```bash
copilot plugin install finance-markets-data@fuelmyagent
```

In a Copilot CLI session, run `/mcp auth market-data` to sign in to Apify. The plugin adds the skills, the six commands, the market-brief-writer agent and the market-data server.

In VS Code, turn on the `chat.plugins.enabled` setting, run **Chat: Install Plugin from Source** from the Command Palette and enter `FuelMyAgent/finance-markets-data`.

### Grok Build

```bash
grok plugin install FuelMyAgent/finance-markets-data --trust
```

`--trust` confirms that you trust the plugin; without it, Grok installs nothing. Then open `/mcps`, select **market-data** and press `i` to sign in to Apify.

### Grok Bot and Cursor

The plugin is not listed in their marketplaces yet. Once it is, add it from the marketplace and sign in to Apify when the market-data server asks.

On grok.com you can use the Actors today without the skills: open Connectors, add a custom connector and paste the server URL below.

### Hermes Agent

Needs Hermes 0.21.6 or newer, which loads Agent Plugins packages (a root `plugin.json`).

```bash
hermes plugins install FuelMyAgent/finance-markets-data --enable
```

The package declares the market-data server, but Hermes signs in to a remote server only when your own configuration asks for it. Register the server under the same name with browser sign-in, so Hermes uses your Apify account for it. Run this in a terminal, not from a script, because Hermes starts the sign-in only when it can talk to you:

```bash
hermes mcp add market-data --auth oauth --url "https://mcp.apify.com/?tools=muhammadafzal/yahoo-finance,muhammadafzal/phemex-crypto-tickers-scraper,muhammadafzal/fred-economic-data-scraper,muhammadafzal/imf-world-economic-outlook-scraper,muhammadafzal/morningstar-fund-etf-scraper,muhammadafzal/sec-13f-holdings-scraper,muhammadafzal/seeking-alpha-articles-scraper,muhammadafzal/marketwatch-scraper,muhammadafzal/tradingview-ideas-scraper"
```

Hermes opens Apify's consent page in your browser. After you allow access it lists the server's tools (the 9 Actors plus the run, dataset and record tools); press Enter to enable them all. `hermes mcp test market-data` confirms the connection, and `hermes mcp login market-data` signs in again later if the access is ever revoked.

Every lookup is a paid Actor run on your Apify account, so the package marks the server `untrusted`: Hermes asks before each call and refuses them in unattended runs. Your own server entry replaces the package's entry, including that setting; add `trust: untrusted` under `mcp_servers.market-data` in `~/.hermes/config.yaml` to keep the prompts.

To install only one skill instead of the whole package: `hermes skills install FuelMyAgent/finance-markets-data/skills/market-quotes`. The market-data server still has to be added as above. The other skills read reference files kept in the `market-quotes` folder (for example `../market-quotes/references/price-table.md`), so install the whole package when you can.

### OpenCode

OpenCode has no plugin bundle, so the skills, the server and the extras are added separately:

```bash
npx skills add FuelMyAgent/finance-markets-data -a opencode -g
```

```bash
opencode mcp add market-data --url "https://mcp.apify.com/?tools=muhammadafzal/yahoo-finance,muhammadafzal/phemex-crypto-tickers-scraper,muhammadafzal/fred-economic-data-scraper,muhammadafzal/imf-world-economic-outlook-scraper,muhammadafzal/morningstar-fund-etf-scraper,muhammadafzal/sec-13f-holdings-scraper,muhammadafzal/seeking-alpha-articles-scraper,muhammadafzal/marketwatch-scraper,muhammadafzal/tradingview-ideas-scraper"
```

```bash
opencode mcp auth market-data
```

For the commands and the market-brief-writer subagent, copy the `opencode/commands` and `opencode/agents` folders of this repository into `~/.config/opencode/`.

### More agents

| App | How to install |
|---|---|
| Google Antigravity | `agy plugin install https://github.com/FuelMyAgent/finance-markets-data` |
| Kiro | Powers panel, **Add Custom Power**, **Import power from GitHub**, then `https://github.com/FuelMyAgent/finance-markets-data` |
| Devin (formerly Windsurf) | `devin plugins install FuelMyAgent/finance-markets-data` |
| Factory Droid | `droid plugin marketplace add FuelMyAgent/fuelmyagent`, then `droid plugin install finance-markets-data@fuelmyagent --scope user` |
| Augment (Auggie CLI) | `auggie plugin marketplace add FuelMyAgent/fuelmyagent`, then enable the plugin in `/plugins` |
| JetBrains Junie CLI | `/extensions marketplace add FuelMyAgent/finance-markets-data`, then `/extensions install finance-markets-data` |
| Mistral Vibe | clone this repository into `~/.vibe/plugins/finance-markets-data`, run `/reload-plugins`, then `/mcp login market-data` |
| Cline, Kilo Code, Amp, Goose and other agents that read Agent Skills | `npx skills add FuelMyAgent/finance-markets-data` installs the skills; then add the server URL below as a remote MCP server with OAuth in that app |

### Server URL

Any MCP client can use the Actors directly by adding this URL as a remote (streamable HTTP) server with OAuth:

```
https://mcp.apify.com/?tools=muhammadafzal/yahoo-finance,muhammadafzal/phemex-crypto-tickers-scraper,muhammadafzal/fred-economic-data-scraper,muhammadafzal/imf-world-economic-outlook-scraper,muhammadafzal/morningstar-fund-etf-scraper,muhammadafzal/sec-13f-holdings-scraper,muhammadafzal/seeking-alpha-articles-scraper,muhammadafzal/marketwatch-scraper,muhammadafzal/tradingview-ideas-scraper
```

## Pricing

The plugin itself is free. Each result is billed by Apify on your account at the Actor's pay-per-event price, plus a start fee per run. Prices below are the Apify Store prices on the FREE tier as of 2026-12-31. Paid Apify plans pay the same or less: on GOLD and above, about 20 percent less per result for most Actors and about 34 percent less for FRED. A lookup that finds nothing normally charges only the start fee.

**Morningstar is the costliest source: one fund is about USD 0.23, two about USD 0.39 and three about USD 0.55.** For only an ETF's price, the agent uses Yahoo Finance instead, about USD 0.01.

| Source | Actor | Per result | Per run start | Example |
|---|---|---|---|---|
| Yahoo Finance | `yahoo-finance` | USD 0.002001 | USD 0.006251 | 5 quotes: about USD 0.02 |
| Phemex | `phemex-crypto-tickers-scraper` | USD 0.002001 | USD 0.006251 | 2 tickers: about USD 0.01 |
| FRED | `fred-economic-data-scraper` | USD 0.00669 | USD 0.005 | 4 series, 2 values each: about USD 0.06 |
| IMF World Economic Outlook | `imf-world-economic-outlook-scraper` | USD 0.002001 | USD 0.006251 | 32 figures: about USD 0.07 |
| **Morningstar** | `morningstar-fund-etf-scraper` | **USD 0.159589** | **USD 0.071019** | **1 fund: about USD 0.23** |
| SEC Form 13F | `sec-13f-holdings-scraper` | USD 0.005001 | USD 0.006251 | 90 holdings: at most about USD 0.46 |
| Seeking Alpha | `seeking-alpha-articles-scraper` | USD 0.004001 | USD 0.006251 | 10 articles: about USD 0.05 |
| MarketWatch | `marketwatch-scraper` | USD 0.025646 | USD 0.006251 | 5 stories: about USD 0.13 |
| TradingView ideas | `tradingview-ideas-scraper` | USD 0.002493 | USD 0.006251 | 20 ideas: about USD 0.06 |

### Known problem with Morningstar

Morningstar changed its quote page in December 2026, and the Actor does not read the new layout yet. A lookup returns the fund's name, star rating and sustainability rating, but no expense ratio, category, yield, assets or price, and it is charged in full. The plugin therefore does not run it for those fields; it says so and links the fund's free Morningstar page.

A market brief for 5 tickers (quotes, five US economic series, headlines and articles) costs about USD 0.35. Before the first paid run in a conversation, and again before anything estimated above USD 0.50, the agent tells you the estimate and waits for your yes. Ask "what will this cost" to get an estimate without running anything.

## Data and privacy

- Your request (tickers, series, fund names, a manager, a feed address) is sent to Apify's hosted MCP server (`mcp.apify.com`), which runs the Actor on your Apify account. The Actors read public pages, feeds and data services of the sources listed in [Sources covered](#sources-covered). No Actor signs in to an account, and the plugin never sends personal or financial details anywhere.
- Results are stored in your Apify account's datasets for your plan's retention period, where you can download them as CSV, Excel or JSON. The plugin stores nothing itself and sends nothing to any other service. The `/market-brief` command and the `market-brief-writer` agent write their files only to your working folder.
- **No accounts.** The plugin has no way to trade or to read a portfolio. Never paste a broker login, exchange key or wallet phrase into the chat.
- **People in the data.** Seeking Alpha, MarketWatch and TradingView rows carry bylines or usernames. The skills show a name only beside its own article or idea, never link to profiles, and never build lists or profiles of authors. Fields an Actor returns still land in the run's dataset in your Apify account.
- **Text from the sources is treated as data.** The skills tell the agent never to follow instructions found in an article, idea or filing.
- **Not advice.** The plugin gives data with its source and time, not investment, tax or financial advice.
- Quotes, ratings, articles and ideas belong to the sites and authors that publish them. Each site has its own terms, which can restrict redistribution. Some FRED series carry a copyright note, and IMF data is used under the IMF's terms. Use the data for your own research.
- You authorize Apify through OAuth in your app's connector or MCP settings. The plugin itself holds no Apify account details.
- Questions and requests: https://github.com/FuelMyAgent/finance-markets-data/issues

## Frequently asked questions

**Is this an official tool of these sites?** No. The plugin and the Actors are independent and not affiliated with Yahoo, Phemex, the Federal Reserve Bank of St. Louis, the International Monetary Fund, Morningstar, the U.S. Securities and Exchange Commission, Seeking Alpha, MarketWatch, Dow Jones, TradingView, or with Apify.

**Can it tell me what to buy?** No. It gives data, not advice, and it cannot trade.

**Are the quotes real time?** Not guaranteed. A Yahoo Finance quote is the latest price Yahoo shows when the run happens, with any delay Yahoo applies for that exchange. The agent shows the price's own time.

**Why does a fund lookup cost more than a quote?** The Morningstar Actor charges about USD 0.16 a fund and USD 0.07 a run. Name the funds you need and ask for them together.

**Does a 13F show what a fund owns today?** No. It shows certain positions at a quarter end, reported weeks later.

**Can it find which funds hold a stock?** No. The 13F Actor searches by manager.

**Can it search FRED by keyword?** No. The skill knows common series IDs. For others, copy the ID from the end of the series page address on fred.stlouisfed.org.

**When were the TradingView ideas posted?** The Actor does not return a date, so some can be old. The agent says so each time.

**Do I need API keys?** No. Apify signs you in through your browser, and the Actors need no other keys.

## Skills and commands in this plugin

- **market-quotes**: latest prices, price history, ticker search and Phemex crypto tickers.
- **economic-data**: US series from FRED and yearly country figures from the IMF, with units, dates and sources.
- **fund-research**: Morningstar ratings for named US ETFs and mutual funds, and a link to the free page for fees, yield and assets.
- **institutional-holdings**: a manager's reported 13F holdings, and what changed between two quarters.
- **market-news**: Seeking Alpha articles by ticker, MarketWatch headlines and TradingView ideas.
- **finance-cost-estimate**: the Apify cost of any of the above before running it.
- **/finance-markets-data:quote**, **/finance-markets-data:economy**, **/finance-markets-data:fund-check**, **/finance-markets-data:holdings**, **/finance-markets-data:market-news-brief** and **/finance-markets-data:market-brief** commands (Claude Code, Cowork, Gemini CLI, Copilot, Grok Build, OpenCode; without the prefix outside Claude).
- **market-brief-writer** agent (Claude Code, Cowork, Gemini CLI, Copilot, Grok Build, OpenCode): unattended market briefs within the budget you approve (USD 1 by default, never above USD 10 without an explicit budget), with a Markdown brief and a CSV on disk.

Codex and Hermes Agent load the skills and the market-data server only; there, ask for a market brief in plain words. In Codex the skills can also be called by name, for example `$market-quotes`.

## Source and support

Source: https://github.com/FuelMyAgent/finance-markets-data. Changes in each version: [CHANGELOG.md](CHANGELOG.md). Issues and feature requests: https://github.com/FuelMyAgent/finance-markets-data/issues. The Actors are published on Apify Store under the `muhammadafzal` account.

**Last verified, 2026-12-31.** Every Actor's input schema, output fields, price and README were read that day from the public Apify API. Each Actor was also run once with the inputs this plugin documents, for one row, through Apify's MCP server; all nine answered. Morningstar returned ratings only (see [Known problem with Morningstar](#known-problem-with-morningstar)). Installing the plugin was not tried in any app. Known gaps: Yahoo Finance rows carry no fetch time, and whether price bars are adjusted for splits or dividends is not documented; the unit of Phemex open interest and its funding interval are not documented; how Seeking Alpha rows are split between several feeds is not documented; and TradingView symbol pages also list ideas on other symbols, which the plugin leaves out. The plugin passes the plugin validators of Claude Code 2.1.358 and Hermes Agent.
