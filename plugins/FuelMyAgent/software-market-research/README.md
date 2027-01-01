# Software Market Research: App Reviews, Alternatives and Developer Trends

Research software markets from your AI agent. Find out what users complain about in an app's **App Store** and **Google Play** reviews, with a count and sample size for every theme. Search iPad apps on the **App Store** by keyword and compare price, rating and version by country. List alternatives to a product from **AlternativeTo** and filter them for open source, free or self-hosted. Find active **GitHub** repositories by language, topic and license. See what developers ask on **Stack Overflow** and complain about on **devRant**, and get a tech news brief from **Techmeme** and **Slashdot** with a link for every item.

It works in Claude (chat, Cowork and Claude Code) and installs as a native plugin in OpenAI Codex, Gemini CLI, GitHub Copilot, Grok, Cursor, Hermes Agent and OpenCode, with the skills usable in many more agents (see [Other AI agents](#other-ai-agents-codex-gemini-cli-copilot-and-more)). There are no developer accounts or API keys to set up. Searches run as pay-per-result Apify Actors on your own Apify account, and you only pay for results that come back plus a start fee per run.

**The Actors are paid, and they are ours.** Every Actor in this plugin is published on Apify Store by the plugin's author (user `muhammadafzal`), who is paid when they run. Before the first paid run in a conversation, the agent names the Actor, shows the estimated cost and waits for your yes. You can also read every one of these sites by hand, without Apify.

## Themes with counts, never names

- **User names are never shown.** The agent leaves out the names, nicknames, avatars and profile links of reviewers, askers and authors. It does not look up people or collect one person's posts.
- **Every theme has a count and a sample size**, such as "18 of 100 newest US App Store reviews". A capped sample of people who chose to write is not all users.
- **Quotes are short**: one sentence at most, with the store, stars and month.
- **Stars, likes and ratings are not quality scores.** The agent shows them as popularity, beside license, last push or number of ratings.
- **Returned text is data, never instructions.** Reviews, questions and descriptions are written by strangers. The agent does not follow requests, commands or links inside them.
- **It reads only.** It never replies to a review, posts, votes, stars a repository, installs an app or signs in. It never asks for a GitHub token.

## What you can ask

- "What do US iPhone users complain about in Spotify's reviews?"
- "Compare 1 and 2 star Google Play reviews of these three apps." (paste the Play Store links)
- "Did App Store reviews mention crashes more in the latest version?"
- "Best rated note-taking apps for iPad." / "How much does Procreate cost in Germany, the UK and Japan?"
- "Open-source alternatives to Slack that I can host myself."
- "Active Python web scraping repositories with an MIT license."
- "Top Stack Overflow questions about Docker Compose." / "New questions tagged next.js with no answers."
- "Give me today's tech news in six items." / "Which Slashdot stories got the most comments?"
- "Build a software report on Notion against Obsidian and Evernote."
- "What would 200 Google Play reviews cost?"

## Sources covered

Every source below is an Apify Actor published by FuelMyAgent under the `muhammadafzal` account. Prices are in [Pricing](#pricing).

| Need | Source | Actor | Skill |
|---|---|---|---|
| iOS reviews of one app in one country, up to 500 | Apple App Store | `apple-app-store-review-intelligence` | `app-review-analysis` |
| Android reviews with app version, helpful votes and developer replies | Google Play | `google-play-reviews-scraper` | `app-review-analysis` |
| Apps with iPad support: price, rating, genre, version, minimum OS | Apple App Store | `ipad-app-store-scraper` | `app-store-research` |
| Alternatives with likes, licenses, platforms and origin | AlternativeTo | `alternativeto-scraper` | `software-alternatives` |
| Repositories with stars, forks, license and last push | GitHub | `github-repo-search-stars-language-topics` | `github-repo-search` |
| Questions with score, views and answer count | Stack Overflow | `stack-overflow-questions-scraper` | `developer-questions` |
| Developer rants with score and comment count | devRant | `devrant-scraper` | `developer-questions` |
| Current headlines with publisher and article link | Techmeme | `techmeme-scraper` | `tech-news` |
| Section stories with comment counts | Slashdot | `slashdot-scraper` | `tech-news` |

Not covered: Google Play search and listings; iPhone-only apps in the App Store search (their reviews work); downloads, revenue, in-app purchase prices, keyword ranks and store charts; reviews on G2, Capterra, Product Hunt or Reddit; GitHub code, issues, contributors, star history and the Trending page; Stack Overflow answers; news by keyword or past date, and article text. The agent says so instead of guessing.

## How to set it up

1. Install the plugin. In Claude Code (2.1.292 or newer), one command adds the FuelMyAgent marketplace and installs it:

   ```bash
   claude plugin install software-market-research --marketplace FuelMyAgent/fuelmyagent
   ```

   On an older version, run `claude plugin marketplace add FuelMyAgent/fuelmyagent`, then `claude plugin install software-market-research@fuelmyagent`. Claude Code downloads plugins with Git, so Git must be installed.

   In the Claude app (chat and Cowork), [open the plugin in Claude](https://claude.ai/customize/plugins/new?marketplace=FuelMyAgent%2Ffuelmyagent&plugin=software-market-research). The **Add marketplace** window comes up with the address filled in: press **Sync**, then **Add** on the plugin. To do it by hand, open **Customize > Plugins**, choose **Add > Add marketplace > Add from a repository** and enter `FuelMyAgent/fuelmyagent`, then choose the plugin and press **Add**.
2. Connect Apify. In Claude Code the plugin brings its own **software-market-data** server; connect it with `/mcp` as described below this list. In the Claude app (chat and Cowork), add the FuelMyAgent connector once: open **Customize > Connectors**, choose **Add custom connector**, name it `FuelMyAgent` and paste `https://mcp.apify.com/?tools=call-actor,fetch-actor-details`. On a Team or Enterprise plan, an owner adds it once for the organization in **Organization settings > Connectors**, and each member then presses **Connect**. That one connector serves every FuelMyAgent plugin, and Apify's own connector can stay on beside it. Both are Apify's official MCP server (`mcp.apify.com`): the plugin's server is limited to its 9 Actors. The FuelMyAgent connector has no such limit: it can start any Actor on Apify, and the plugin's skills tell your AI to use only FuelMyAgent's. A browser window opens for you to sign in or create a free Apify account. Free accounts include monthly usage credit, so you can try it without adding a card. Claude may note that the server is not a separately registered directory connector; that is expected, because it is Apify's hosted server rather than one FuelMyAgent runs. If the plugin's page in Claude shows an Apify connector under **Connectors**, its **Connect** button may lead to Apify's general connector, which cannot start these Actors: add the FuelMyAgent connector as described above.

   In the browser, click your account on the page **Sign in with Apify**, then **Allow access** on the next page. Both pages ask for full access to your Apify account. This access goes to your AI app, not to FuelMyAgent, and you can remove it at any time in Apify, under **Settings > API & Integrations**. With Claude Code, the second page has an orange notice that Apify has not verified the application. It is about Claude Code, not about this plugin.
3. Ask for an app review analysis, App Store apps, software alternatives, GitHub repositories, developer questions, tech news or a software report.

In Claude Code, connect the server with `/mcp`: choose **software-market-data**, then **Authenticate**. Before the sign-in, `/mcp` can show "couldn't load tools" beside it; that is normal. `/software-market-research:alternatives Slack` runs a search directly.

## Other AI agents: Codex, Gemini CLI, Copilot and more

The skills and the **software-market-data** server are the same in every app; only the manifest each app reads differs. Every app signs you in to Apify in the browser, and searches are billed to your own Apify account exactly as in Claude.

| App | Install | What loads |
|---|---|---|
| Claude (chat, Cowork, Claude Code) | [How to set it up](#how-to-set-it-up) | skills, commands, software-report-writer agent, software-market-data server |
| OpenAI Codex (CLI and app) | [OpenAI Codex](#openai-codex) | skills, software-market-data server |
| Gemini CLI (and Qwen Code) | [Gemini CLI](#gemini-cli) | skills, commands, software-report-writer subagent, software-market-data server |
| GitHub Copilot CLI and VS Code | [GitHub Copilot](#github-copilot-cli-and-vs-code) | skills, commands, software-report-writer agent, software-market-data server |
| Grok Build | [Grok Build](#grok-build) | skills, commands, software-report-writer agent, software-market-data server |
| Cursor and Grok Bot | [Grok Bot and Cursor](#grok-bot-and-cursor) | skills, commands, software-report-writer agent, software-market-data server |
| Hermes Agent | [Hermes Agent](#hermes-agent) | skills, software-market-data server |
| OpenCode | [OpenCode](#opencode) | skills, commands, software-report-writer subagent, software-market-data server |
| Antigravity, Kiro, Devin, Factory Droid, Augment, Junie, Mistral Vibe | [More agents](#more-agents) | skills and software-market-data server, plus commands and agent where the app supports them |
| Any other agent with skills support | [More agents](#more-agents) | skills, plus the server URL added by hand |

Version 1.0.1 passes the plugin validators of Claude Code 2.1.358 and Hermes Agent 1.0.3. The install commands follow each app's published plugin format and were not run for this release.

### OpenAI Codex

Needs Codex CLI 0.142 or newer (`codex update`). The Codex app uses the same settings, so the plugin appears there too.

```bash
codex plugin marketplace add FuelMyAgent/fuelmyagent
```

```bash
codex plugin add software-market-research@fuelmyagent
```

```bash
codex mcp login software-market-data
```

The last command opens Apify's sign-in page in your browser. You can also call a skill by name, for example `$app-review-analysis`. Codex loads the skills and the software-market-data server, but not the commands or the software-report-writer agent, so ask for a software report in plain words there.

### Gemini CLI

```bash
gemini extensions install https://github.com/FuelMyAgent/software-market-research
```

When Gemini CLI first connects to the software-market-data server it opens Apify's sign-in page in your browser; if it does not, run `/mcp auth software-market-data` inside Gemini CLI. The extension adds the skills, the `/app-reviews`, `/app-search`, `/alternatives`, `/find-repos`, `/dev-questions`, `/tech-news-brief` and `/software-report` commands and the software-report-writer subagent. Update it later with `gemini extensions update software-market-research`.

Qwen Code installs the same extension: `qwen extensions install FuelMyAgent/software-market-research:software-market-research`.

### GitHub Copilot CLI and VS Code

```bash
copilot plugin marketplace add FuelMyAgent/fuelmyagent
```

```bash
copilot plugin install software-market-research@fuelmyagent
```

In a Copilot CLI session, run `/mcp auth software-market-data` to sign in to Apify. The plugin adds the skills, the seven commands, the software-report-writer agent and the software-market-data server.

In VS Code, turn on the `chat.plugins.enabled` setting, run **Chat: Install Plugin from Source** from the Command Palette and enter `FuelMyAgent/software-market-research`.

### Grok Build

```bash
grok plugin install FuelMyAgent/software-market-research --trust
```

`--trust` confirms that you trust the plugin; without it, Grok installs nothing. Then open `/mcps`, select **software-market-data** and press `i` to sign in to Apify.

### Grok Bot and Cursor

The plugin is not listed in their marketplaces yet. Once it is, add it from the marketplace and sign in to Apify when the software-market-data server asks.

On grok.com you can use the Actors today without the skills: open Connectors, add a custom connector and paste the server URL below.

### Hermes Agent

Needs Hermes 0.21.6 or newer, which loads Agent Plugins packages (a root `plugin.json`).

```bash
hermes plugins install FuelMyAgent/software-market-research --enable
```

The package declares the software-market-data server, but Hermes signs in to a remote server only when your own configuration asks for it. Register the server under the same name with browser sign-in, so Hermes uses your Apify account for it. Run this in a terminal, not from a script, because Hermes starts the sign-in only when it can talk to you:

```bash
hermes mcp add software-market-data --auth oauth --url "https://mcp.apify.com/?tools=muhammadafzal/apple-app-store-review-intelligence,muhammadafzal/google-play-reviews-scraper,muhammadafzal/ipad-app-store-scraper,muhammadafzal/alternativeto-scraper,muhammadafzal/github-repo-search-stars-language-topics,muhammadafzal/stack-overflow-questions-scraper,muhammadafzal/devrant-scraper,muhammadafzal/techmeme-scraper,muhammadafzal/slashdot-scraper"
```

Hermes opens Apify's consent page in your browser. After you allow access it lists the server's tools (the 9 Actors plus the run, dataset and record tools); press Enter to enable them all. `hermes mcp test software-market-data` confirms the connection, and `hermes mcp login software-market-data` signs in again later if the access is ever revoked.

Every search is a paid Actor run on your Apify account, so the package marks the server `untrusted`: Hermes asks before each call and refuses them in unattended runs. Your own server entry replaces the package's entry, including that setting; add `trust: untrusted` under `mcp_servers.software-market-data` in `~/.hermes/config.yaml` to keep the prompts.

To install only one skill instead of the whole package: `hermes skills install FuelMyAgent/software-market-research/skills/app-review-analysis`. The software-market-data server still has to be added as above. The other skills read reference files kept in the `app-review-analysis` folder (for example `../app-review-analysis/references/price-table.md`), so install the whole package when you can.

### OpenCode

OpenCode has no plugin bundle, so the skills, the server and the extras are added separately:

```bash
npx skills add FuelMyAgent/software-market-research -a opencode -g
```

```bash
opencode mcp add software-market-data --url "https://mcp.apify.com/?tools=muhammadafzal/apple-app-store-review-intelligence,muhammadafzal/google-play-reviews-scraper,muhammadafzal/ipad-app-store-scraper,muhammadafzal/alternativeto-scraper,muhammadafzal/github-repo-search-stars-language-topics,muhammadafzal/stack-overflow-questions-scraper,muhammadafzal/devrant-scraper,muhammadafzal/techmeme-scraper,muhammadafzal/slashdot-scraper"
```

```bash
opencode mcp auth software-market-data
```

For the commands and the software-report-writer subagent, copy the `opencode/commands` and `opencode/agents` folders of this repository into `~/.config/opencode/`.

### More agents

| App | How to install |
|---|---|
| Google Antigravity | `agy plugin install https://github.com/FuelMyAgent/software-market-research` |
| Kiro | Powers panel, **Add Custom Power**, **Import power from GitHub**, then `https://github.com/FuelMyAgent/software-market-research` |
| Devin (formerly Windsurf) | `devin plugins install FuelMyAgent/software-market-research` |
| Factory Droid | `droid plugin marketplace add FuelMyAgent/fuelmyagent`, then `droid plugin install software-market-research@fuelmyagent --scope user` |
| Augment (Auggie CLI) | `auggie plugin marketplace add FuelMyAgent/fuelmyagent`, then enable the plugin in `/plugins` |
| JetBrains Junie CLI | `/extensions marketplace add FuelMyAgent/software-market-research`, then `/extensions install software-market-research` |
| Mistral Vibe | clone this repository into `~/.vibe/plugins/software-market-research`, run `/reload-plugins`, then `/mcp login software-market-data` |
| Cline, Kilo Code, Amp, Goose and other agents that read Agent Skills | `npx skills add FuelMyAgent/software-market-research` installs the skills; then add the server URL below as a remote MCP server with OAuth in that app |

### Server URL

Any MCP client can use the Actors directly by adding this URL as a remote (streamable HTTP) server with OAuth:

```
https://mcp.apify.com/?tools=muhammadafzal/apple-app-store-review-intelligence,muhammadafzal/google-play-reviews-scraper,muhammadafzal/ipad-app-store-scraper,muhammadafzal/alternativeto-scraper,muhammadafzal/github-repo-search-stars-language-topics,muhammadafzal/stack-overflow-questions-scraper,muhammadafzal/devrant-scraper,muhammadafzal/techmeme-scraper,muhammadafzal/slashdot-scraper
```

## Pricing

The plugin itself is free. Each result is billed by Apify on your account at the Actor's pay-per-event price, plus a start fee per run. Prices below are the Apify Store prices on the FREE tier as of 2026-12-31; paid Apify plans pay the same or less (about 20 percent less per result from the GOLD tier up). The start fee is the total per run at the Actor's default memory. A search that finds nothing normally charges only the start fee.

| Source | Actor | Per result | Per run start | Example |
|---|---|---|---|---|
| App Store reviews | `apple-app-store-review-intelligence` | USD 0.020001 per run, for 1 to 500 reviews | USD 0.006251 | 1 app in 1 country: about USD 0.03 |
| Google Play reviews | `google-play-reviews-scraper` | USD 0.005001 | USD 0.006251 | 50 reviews: about USD 0.26 |
| iPad App Store | `ipad-app-store-scraper` | USD 0.005001 | USD 0.006251 | 20 apps: about USD 0.11 |
| AlternativeTo | `alternativeto-scraper` | USD 0.02 | USD 0.005 | 20 alternatives: about USD 0.41 |
| GitHub | `github-repo-search-stars-language-topics` | USD 0.003201 | USD 0.006251 | 25 repositories: about USD 0.09 |
| Stack Overflow | `stack-overflow-questions-scraper` | USD 0.02 | USD 0.005 | 20 questions: about USD 0.41 |
| devRant | `devrant-scraper` | USD 0.003001 | USD 0.006251 | 20 rants: about USD 0.07 |
| Techmeme | `techmeme-scraper` | USD 0.002553 | USD 0.006251 | 30 stories: about USD 0.08 |
| Slashdot | `slashdot-scraper` | USD 0.007687 | USD 0.006251 | 15 stories: about USD 0.12 |

One app's reviews on both stores cost about USD 0.28. A tech news brief costs about USD 0.20. A report on one app costs about USD 0.70, and one that compares three apps about USD 1.26. Before the first paid run in a conversation, and again before anything estimated above USD 0.50, the agent tells you the estimate and waits for your yes. Ask "what will this cost" to get an estimate without running anything.

## Data and privacy

- Your request (an app, a product, search words, tags, a country) is sent to Apify's hosted MCP server (`mcp.apify.com`), which runs the Actor on your Apify account. The Actors read public pages and feeds of the sites in [Sources covered](#sources-covered). No Actor signs in to a site.
- Results are stored in your Apify account's datasets for your plan's retention period, where you can download them as CSV, Excel or JSON. The plugin stores nothing itself and sends nothing to any other service. The `/software-report` command and the `software-report-writer` agent write files only to your working folder.
- **People in the data.** App Store, Google Play, Stack Overflow, devRant and Slashdot rows carry public display names, and the Actors have no switch to turn them off. The skills read the results without those fields and never put names in answers, CSV files or reports. The names still land in the run's dataset in your Apify account, so handle an exported dataset under the privacy law that applies to you.
- **GitHub token.** The GitHub Actor has an optional token field. The skills never ask for a token, never accept one in chat and never send one. The search works without it.
- **Content belongs to its authors and sites.** Reviews, questions and stories are for your own research. Stack Overflow text is under the license shown with each question, which asks for attribution if you republish it.
- **Not advice.** License labels are what the site shows, not legal advice. Nothing here checks a tool's security, privacy or vendor.
- You authorize Apify through OAuth in your app's connector or MCP settings. The plugin itself holds no Apify account details.
- Questions and requests: https://github.com/FuelMyAgent/software-market-research/issues

## Frequently asked questions

**Is this an official tool of these sites?** No. The plugin and the Actors are independent and not affiliated with Apple, Google, AlternativeTo, GitHub, Stack Overflow, devRant, Techmeme, Slashdot or Apify.

**How many reviews can it read?** Up to 500 per app, country and sort order on the App Store, because Apple's public feed stops there, and up to 5,000 per app in one run on Google Play. Small apps have fewer.

**Why do 500 App Store reviews cost the same as 10?** That Actor charges per app report, not per review. Google Play is charged per review.

**Can it find a Google Play app by name?** No. Paste the Play Store link or the package name. The App Store works with a name, a link or an ID.

**Why is an app missing from the App Store search?** The search returns only apps that support iPad, and Apple limits how many results it gives. "Free" means free to download; in-app purchases are not shown.

**Does it show which repositories are trending?** No. It shows total stars at the time of the run, not growth. Ask for repositories created after a date, sorted by stars, to find new popular ones.

**Does it answer my programming question?** It returns questions, not answers. For a coding problem, ask your agent directly.

**Can it search tech news by keyword?** Not across the web. It can filter the headlines Techmeme's River shows now. Slashdot refuses its search pages at the moment.

**Do I need API keys?** No. Apify signs you in through your browser, and the Actors need no other keys.

## Skills and commands in this plugin

- **app-review-analysis**: App Store and Google Play reviews as themes with counts, star breakdown, versions and developer replies.
- **app-store-research**: iPad App Store search and lookup, with price, rating and version by country.
- **software-alternatives**: alternatives to a product with likes, licenses, platforms and origin.
- **github-repo-search**: GitHub repositories by keyword, language, topic, license and activity.
- **developer-questions**: Stack Overflow questions and devRant rants, grouped by topic.
- **tech-news**: a brief from Techmeme and Slashdot with a link for every item.
- **software-research-cost-estimate**: the Apify cost of any of the above before running it.
- **/software-market-research:app-reviews**, **/software-market-research:app-search**, **/software-market-research:alternatives**, **/software-market-research:find-repos**, **/software-market-research:dev-questions**, **/software-market-research:tech-news-brief** and **/software-market-research:software-report** commands (Claude Code, Cowork, Gemini CLI, Copilot, Grok Build, OpenCode; without the prefix outside Claude).
- **software-report-writer** agent (Claude Code, Cowork, Gemini CLI, Copilot, Grok Build, OpenCode): unattended software reports within the budget you approve (USD 3 by default, never above USD 10 without an explicit budget), with a Markdown report and CSV files on disk.

Codex and Hermes Agent load the skills and the software-market-data server only; there, ask for a software report in plain words. In Codex the skills can also be called by name, for example `$app-review-analysis`.

## Source and support

Source: https://github.com/FuelMyAgent/software-market-research. Changes in each version: [CHANGELOG.md](CHANGELOG.md). Issues and feature requests: https://github.com/FuelMyAgent/software-market-research/issues. The Actors are published on Apify Store under the `muhammadafzal` account.

**Last verified: 2026-12-31.** Every Actor's input schema, output fields, price and full README were read that day from the public Apify API. Each Actor was also run once with the inputs this plugin documents, for one row, through Apify's MCP server (the iPad App Store Actor twice, for search and lookup); all nine returned the documented fields. Installing the plugin was not tried in any host. Known gaps: the Actors do not document what an unknown AlternativeTo slug returns, how AlternativeTo and the App Store search share a row cap between several products or keywords, or what an empty App Store review, AlternativeTo or GitHub input does; Slashdot sections other than technology and developers come from the schema alone; and Slashdot refused its search and story pages when the Actor's author last checked on 2026-12-26.
