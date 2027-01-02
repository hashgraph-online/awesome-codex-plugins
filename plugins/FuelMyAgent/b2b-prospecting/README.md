# B2B Prospecting: Company Lookup, Agencies and Lead Enrichment

Do the research part of business-to-business prospecting from your AI agent. Paste LinkedIn company links and get industry, employee count, location and website in one table. Ask for agencies by service and city and get a Clutch shortlist with hourly rate band, minimum project size, team size and rating. Hand over a list of companies or domains and get industry, size, headquarters, a fit score against your ideal customer and a draft opener, each with a confidence label and source links. Turn client feedback you already hold into pain points per agency, and flag throwaway email domains in a sign-up list. The plugin draws on **LinkedIn** public pages, **Clutch**, **AI enrichment with web search**, **review text you supply** and the **open-source disposable email domains list**.

It works in Claude (chat, Cowork and Claude Code) and is packaged as a native plugin for OpenAI Codex, Gemini CLI, GitHub Copilot, Grok, Cursor, Hermes Agent and OpenCode, with the skills usable in many more agents (see [Other AI agents](#other-ai-agents-codex-gemini-cli-copilot-and-more)). There are no developer accounts to set up. Lookups run as pay-per-result Apify Actors on your own Apify account, and you only pay for results that come back plus a start fee per run.

The Actors are published on Apify Store by the plugin's author (FuelMyAgent; the Store lists the publisher as Muhammad Afzal, user `muhammadafzal`), who is paid when they run. Before the first paid run in a conversation, the agent names the Actor, shows the estimated cost and waits for your yes. You can also open LinkedIn and Clutch pages by hand, without Apify.

## Permitted use

This plugin is for **lawful business-to-business work**: researching companies, confirming where a business contact works, choosing a supplier and cleaning your own lead list. Some of the data is about named people, so these rules apply in every skill:

- **Only people you name, for a business purpose.** The agent reads a person's LinkedIn profile only from a link you supply and only after you say what the business purpose is. It never searches for people, never guesses a profile link, and declines to look up or watch a private individual.
- **No decisions about a person.** The plugin is **not a consumer reporting agency**, and its results are **not consumer reports**. It must not be used to screen or rank people for **employment, credit, housing or tenancy, or insurance**.
- **Business fields only.** Answers and files hold a contact's name, role, company and business location. Photos, personal posts, activity, recommendations, similar profiles, education and About text are left out. Sensitive traits are never inferred or recorded. Reviewer names are never shown.
- **No guessed contact details, and no messages.** The agent never makes up an email address or phone number and never sends anything. Opener lines are drafts for you to edit.
- **Opt-outs are honored.** Give the agent your do-not-contact list, and it removes those entries before any run.
- **You are responsible for the law that applies to you.** Names and business contact data can be personal data under GDPR and similar laws, even when public. Marketing emails fall under rules such as CAN-SPAM, CASL and PECR. This is not legal advice.
- **Site terms.** The Actors never log in to LinkedIn. LinkedIn's and Clutch's own terms restrict automated collection, and neither site has approved this plugin. The agent tells you before the first run on either site, so you can decide whether your use is permitted.

## What you can ask

- "Get industry, employee count and website for these 10 LinkedIn company pages."
- "Here is the LinkedIn profile of our contact at a supplier. Which company does the profile show?"
- "Shortlist 10 web development agencies in Denver from Clutch." / "Which of them take projects under 25,000 dollars?"
- "What do clients praise and criticize in this agency's Clutch reviews?"
- "Here is feedback from our clients about three agencies. What are the main pain points?"
- "Add industry, size and headquarters to these 20 domains and score them against our ideal customer."
- "Write a one-line opener for each of these companies. We sell customer-feedback software."
- "Which of these sign-up emails use a throwaway domain?"
- "What would it cost to enrich 50 companies?"

The agent picks the Actor, shows the cost, waits for the run and returns one table with the source, the read date and the Apify cost worked out from the published prices.

## Sources covered

Every source below is an Apify Actor published by FuelMyAgent under the `muhammadafzal` account. Prices are in [Pricing](#pricing).

| Need | Source | Actor | Skill |
|---|---|---|---|
| Company name, industry, employee count, location, website | LinkedIn company pages, from links | `muhammadafzal/linkedin-people-company-lead-suite` | `linkedin-lookup` |
| A business contact's name, company and location, as far as the public profile shows them | LinkedIn public profiles, from links | `muhammadafzal/linkedin-profile-data-extractor` | `linkedin-lookup` |
| Agencies by service and city: rate band, minimum project, team size, rating, services, website | Clutch | `muhammadafzal/clutch-agency-leads-intelligence` | `agency-finder` |
| Pain points, strengths, dealbreakers and quick wins; optional email from the agency's own site | review text you supply | `muhammadafzal/analyze-agency-reviews` | `agency-review-analysis` |
| Industry, size, headquarters, fit score, opener draft | an AI model with web search | `muhammadafzal/ai-lead-enrichment` | `lead-enrichment` |
| Throwaway email domains | the open-source disposable email domains list | `muhammadafzal/disposable-email-domains-scraper` | `disposable-email-check` |

Not covered: searching LinkedIn for people or companies, current job titles from LinkedIn, Sales Navigator, finding or verifying email addresses, phone numbers, agencies that are not on Clutch, collecting reviews from other sites for the pain-point analysis, and sending messages. The agent says so instead of guessing.

## How to set it up

1. Install the plugin. In Claude Code (2.1.292 or newer), one command adds the FuelMyAgent marketplace and installs it:

   ```bash
   claude plugin install b2b-prospecting --marketplace FuelMyAgent/fuelmyagent
   ```

   On an older version, run `claude plugin marketplace add FuelMyAgent/fuelmyagent`, then `claude plugin install b2b-prospecting@fuelmyagent`. Claude Code downloads plugins with Git, so Git must be installed.

   In the Claude app (chat and Cowork), [open the plugin in Claude](https://claude.ai/customize/plugins/new?marketplace=FuelMyAgent%2Ffuelmyagent&plugin=b2b-prospecting). The **Add marketplace** window comes up with the address filled in: press **Sync**, then **Add** on the plugin. To do it by hand, open **Customize > Plugins**, choose **Add > Add marketplace > Add from a repository** and enter `FuelMyAgent/fuelmyagent`, then choose the plugin and press **Add**.
2. Connect Apify. In Claude Code the plugin brings its own **prospecting-data** server; connect it with `/mcp` as described below this list. In the Claude app (chat and Cowork), add the FuelMyAgent connector once: open **Customize > Connectors**, choose **Add custom connector**, name it `FuelMyAgent` and paste `https://mcp.apify.com/?tools=call-actor,fetch-actor-details`. On a Team or Enterprise plan, an owner adds it once for the organization in **Organization settings > Connectors**, and each member then presses **Connect**. That one connector serves every FuelMyAgent plugin, and Apify's own connector can stay on beside it. Both are Apify's official MCP server (`mcp.apify.com`): the plugin's server is limited to its 6 Actors. The FuelMyAgent connector has no such limit: it can start any Actor on Apify, and the plugin's skills tell your AI to use only FuelMyAgent's. A browser window opens for you to sign in or create a free Apify account. Free accounts include monthly usage credit, so you can try it without adding a card. Claude may note that the server is not a separately registered directory connector; that is expected, because it is Apify's hosted server rather than one FuelMyAgent runs. If the plugin's page in Claude shows an Apify connector under **Connectors**, its **Connect** button may lead to Apify's general connector, which cannot start these Actors: add the FuelMyAgent connector as described above.

   In the browser, click your account on the page **Sign in with Apify**, then **Allow access** on the next page. Both pages ask for full access to your Apify account. This access goes to your AI app, not to FuelMyAgent, and you can remove it at any time in Apify, under **Settings > API & Integrations**. With Claude Code, the second page has an orange notice that Apify has not verified the application. It is about Claude Code, not about this plugin.
3. Ask for a company lookup, an agency shortlist, a review analysis, lead enrichment or an email domain check.

In Claude Code, connect the server with `/mcp`: choose **prospecting-data**, then **Authenticate**. Before the sign-in, `/mcp` can show "couldn't load tools" beside it; that is normal. `/b2b-prospecting:find-agencies web development in Denver` starts a shortlist directly (it still asks before the paid run).

## Other AI agents: Codex, Gemini CLI, Copilot and more

The skills and the **prospecting-data** server are the same in every app; only the manifest each app reads differs. Every app signs you in to Apify in the browser, and lookups are billed to your own Apify account exactly as in Claude.

| App | Install | What loads |
|---|---|---|
| Claude (chat, Cowork, Claude Code) | [How to set it up](#how-to-set-it-up) | skills, commands, prospect-list-builder agent, prospecting-data server |
| OpenAI Codex (CLI and app) | [OpenAI Codex](#openai-codex) | skills, prospecting-data server |
| Gemini CLI (and Qwen Code) | [Gemini CLI](#gemini-cli) | skills, commands, prospect-list-builder subagent, prospecting-data server |
| GitHub Copilot CLI and VS Code | [GitHub Copilot](#github-copilot-cli-and-vs-code) | skills, commands, prospect-list-builder agent, prospecting-data server |
| Grok Build | [Grok Build](#grok-build) | skills, commands, prospect-list-builder agent, prospecting-data server |
| Cursor and Grok Bot | [Grok Bot and Cursor](#grok-bot-and-cursor) | skills, commands, prospect-list-builder agent, prospecting-data server |
| Hermes Agent | [Hermes Agent](#hermes-agent) | skills, prospecting-data server |
| OpenCode | [OpenCode](#opencode) | skills, commands, prospect-list-builder subagent, prospecting-data server |
| Antigravity, Kiro, Devin, Factory Droid, Augment, Junie, Mistral Vibe | [More agents](#more-agents) | skills and prospecting-data server, plus commands and agent where the app supports them |
| Any other agent with skills support | [More agents](#more-agents) | skills, plus the server URL added by hand |

Version 1.0.1 passes the plugin validators of Claude Code 2.1.358 and Hermes Agent 1.0.3. The install commands follow each app's published plugin format and the steps of FuelMyAgent's earlier plugins; they were not run for this release.

### OpenAI Codex

Needs Codex CLI 0.142 or newer (`codex update`). The Codex app uses the same settings, so the plugin appears there too.

```bash
codex plugin marketplace add FuelMyAgent/fuelmyagent
```

```bash
codex plugin add b2b-prospecting@fuelmyagent
```

```bash
codex mcp login prospecting-data
```

The last command opens Apify's sign-in page in your browser. You can also call a skill by name, for example `$linkedin-lookup`. Codex loads the skills and the prospecting-data server, but not the commands or the prospect-list-builder agent, so ask for a prospect list in plain words there.

### Gemini CLI

```bash
gemini extensions install https://github.com/FuelMyAgent/b2b-prospecting
```

When Gemini CLI first connects to the prospecting-data server it opens Apify's sign-in page in your browser; if it does not, run `/mcp auth prospecting-data` inside Gemini CLI. The extension adds the skills, the `/prospect-lookup`, `/find-agencies`, `/agency-pain-points`, `/enrich-leads` and `/check-email-domains` commands and the prospect-list-builder subagent. Update it later with `gemini extensions update b2b-prospecting`.

Qwen Code installs the same extension: `qwen extensions install FuelMyAgent/b2b-prospecting:b2b-prospecting`.

### GitHub Copilot CLI and VS Code

```bash
copilot plugin marketplace add FuelMyAgent/fuelmyagent
```

```bash
copilot plugin install b2b-prospecting@fuelmyagent
```

In a Copilot CLI session, run `/mcp auth prospecting-data` to sign in to Apify. The plugin adds the skills, the five commands, the prospect-list-builder agent and the prospecting-data server.

In VS Code, turn on the `chat.plugins.enabled` setting, run **Chat: Install Plugin from Source** from the Command Palette and enter `FuelMyAgent/b2b-prospecting`.

### Grok Build

```bash
grok plugin install FuelMyAgent/b2b-prospecting --trust
```

`--trust` confirms that you trust the plugin; without it, Grok installs nothing. Then open `/mcps`, select **prospecting-data** and press `i` to sign in to Apify.

### Grok Bot and Cursor

The plugin is not listed in their marketplaces yet. Once it is, add it from the marketplace and sign in to Apify when the prospecting-data server asks.

On grok.com you can use the Actors today without the skills: open Connectors, add a custom connector and paste the server URL below.

### Hermes Agent

Needs Hermes 0.21.6 or newer, which loads Agent Plugins packages (a root `plugin.json`).

```bash
hermes plugins install FuelMyAgent/b2b-prospecting --enable
```

The package declares the prospecting-data server, but Hermes signs in to a remote server only when your own configuration asks for it. Register the server under the same name with browser sign-in, so Hermes uses your Apify account for it. Run this in a terminal, not from a script, because Hermes starts the sign-in only when it can talk to you:

```bash
hermes mcp add prospecting-data --auth oauth --url "https://mcp.apify.com/?tools=muhammadafzal/linkedin-people-company-lead-suite,muhammadafzal/linkedin-profile-data-extractor,muhammadafzal/clutch-agency-leads-intelligence,muhammadafzal/analyze-agency-reviews,muhammadafzal/ai-lead-enrichment,muhammadafzal/disposable-email-domains-scraper"
```

Hermes opens Apify's consent page in your browser. After you allow access it lists the server's tools (the 6 Actors plus the run, dataset and record tools); press Enter to enable them all. `hermes mcp test prospecting-data` confirms the connection, and `hermes mcp login prospecting-data` signs in again later if the access is ever revoked.

Every lookup is a paid Actor run on your Apify account, so the package marks the server `untrusted`: Hermes asks before each call and refuses them in unattended runs. Your own server entry replaces the package's entry, including that setting; add `trust: untrusted` under `mcp_servers.prospecting-data` in `~/.hermes/config.yaml` to keep the prompts.

To install only one skill instead of the whole package: `hermes skills install FuelMyAgent/b2b-prospecting/skills/linkedin-lookup`. The prospecting-data server still has to be added as above. The other skills read reference files kept in the `linkedin-lookup` folder (for example `../linkedin-lookup/references/price-table.md`), so install the whole package when you can.

### OpenCode

OpenCode has no plugin bundle, so the skills, the server and the extras are added separately:

```bash
npx skills add FuelMyAgent/b2b-prospecting -a opencode -g
```

```bash
opencode mcp add prospecting-data --url "https://mcp.apify.com/?tools=muhammadafzal/linkedin-people-company-lead-suite,muhammadafzal/linkedin-profile-data-extractor,muhammadafzal/clutch-agency-leads-intelligence,muhammadafzal/analyze-agency-reviews,muhammadafzal/ai-lead-enrichment,muhammadafzal/disposable-email-domains-scraper"
```

```bash
opencode mcp auth prospecting-data
```

For the commands and the prospect-list-builder subagent, copy the `opencode/commands` and `opencode/agents` folders of this repository into `~/.config/opencode/`.

### More agents

| App | How to install |
|---|---|
| Google Antigravity | `agy plugin install https://github.com/FuelMyAgent/b2b-prospecting` |
| Kiro | Powers panel, **Add Custom Power**, **Import power from GitHub**, then `https://github.com/FuelMyAgent/b2b-prospecting` |
| Devin (formerly Windsurf) | `devin plugins install FuelMyAgent/b2b-prospecting` |
| Factory Droid | `droid plugin marketplace add FuelMyAgent/fuelmyagent`, then `droid plugin install b2b-prospecting@fuelmyagent --scope user` |
| Augment (Auggie CLI) | `auggie plugin marketplace add FuelMyAgent/fuelmyagent`, then enable the plugin in `/plugins` |
| JetBrains Junie CLI | `/extensions marketplace add FuelMyAgent/b2b-prospecting`, then `/extensions install b2b-prospecting` |
| Mistral Vibe | clone this repository into `~/.vibe/plugins/b2b-prospecting`, run `/reload-plugins`, then `/mcp login prospecting-data` |
| Cline, Kilo Code, Amp, Goose and other agents that read Agent Skills | `npx skills add FuelMyAgent/b2b-prospecting` installs the skills; then add the server URL below as a remote MCP server with OAuth in that app |

### Server URL

Any MCP client can use the Actors directly by adding this URL as a remote (streamable HTTP) server with OAuth:

```
https://mcp.apify.com/?tools=muhammadafzal/linkedin-people-company-lead-suite,muhammadafzal/linkedin-profile-data-extractor,muhammadafzal/clutch-agency-leads-intelligence,muhammadafzal/analyze-agency-reviews,muhammadafzal/ai-lead-enrichment,muhammadafzal/disposable-email-domains-scraper
```

## Pricing

The plugin itself is free. Each result is billed by Apify on your account at the Actor's pay-per-event price, plus a start fee per run. Prices below are the Apify Store prices on the FREE tier as of 2026-12-31. Paid Apify plans pay less per row: on the top tiers about 20 percent less, and about 36 percent less for the email domain check.

| Source | Actor | Per result | Per run start | Example |
|---|---|---|---|---|
| LinkedIn company pages | `linkedin-people-company-lead-suite` | USD 0.010001 | USD 0.006251 | 10 companies: about USD 0.11 |
| LinkedIn profiles | `linkedin-profile-data-extractor` | USD 0.025 | USD 0.00625 | 10 profiles: about USD 0.26 |
| Clutch agencies | `clutch-agency-leads-intelligence` | USD 0.080001 | USD 0.010001 | 10 agencies: about USD 0.81 |
| Agency review analysis | `analyze-agency-reviews` | USD 0.100001 per agency, plus USD 0.050001 when a business email is found | USD 0.006251 | 5 agencies: about USD 0.51, or up to 0.76 with emails |
| AI lead enrichment | `ai-lead-enrichment` | USD 0.050001 | USD 0.010001 | 10 leads: about USD 0.51 |
| Email domain check | `disposable-email-domains-scraper` | USD 0.011 | USD 0.00005 | 10 domains: about USD 0.11 |

A shortlist of 10 Clutch agencies with AI enrichment of all 10 costs about USD 1.32. Before the first paid run in a conversation, and again before anything further estimated above USD 0.50, the agent tells you the estimate and waits for your yes. Ask "what will this cost" to get an estimate without running anything. The full price list, with billed defaults, is in [price-table.md](skills/linkedin-lookup/references/price-table.md).

## Data and privacy

- Your request (LinkedIn links, a Clutch link, company names or domains, review text, email domains) is sent to Apify's hosted MCP server (`mcp.apify.com`), which runs the Actor on your Apify account. The LinkedIn company Actor can use a public-data provider for a page. The enrichment Actor sends each lead to its AI model with web search, so do not put confidential notes in it. The review Actor's themes come from phrase lists, and its README says that reviews are not sent to an outside AI model.
- **People in the data.** The LinkedIn profile Actor also writes photos, education, posts and other public fields to the run's dataset in your Apify account. The Clutch Actor writes reviewer names when reviews are on. The skills do not read or show those fields, but they are in your dataset: delete the run's dataset in Apify when you no longer need it, and handle it under the privacy law that applies to you.
- Results are stored in your Apify account's datasets for your plan's retention period. The plugin stores nothing itself and sends nothing to any other service. CSV files and reports are written only to your working folder.
- For the email check, only the part after the `@` is sent, not the address.
- **AI output.** Enrichment values, fit scores and openers are model output from web results. They can be wrong or out of date. Each row shows its confidence and source links, and the agent never calls it verified.
- The plugin sends no emails, connection requests or forms. See [Permitted use](#permitted-use) for what it declines.
- You authorize Apify through OAuth in your app's connector or MCP settings. The plugin itself holds no Apify account details and never asks for a LinkedIn password or cookie.
- Questions and requests: https://github.com/FuelMyAgent/b2b-prospecting/issues

## Frequently asked questions

**Is this an official tool of LinkedIn or Clutch?** No. The plugin and the Actors are independent and not affiliated with or approved by LinkedIn, Clutch or Apify.

**Does it need my LinkedIn account?** No. It never logs in and never asks for a password or cookies. It reads what a signed-out visitor or a public-data provider can see, so parts of many profiles are hidden.

**Can it find the marketing director of a company for me?** No. It does not search for people. Paste a profile link and say what the business purpose is.

**Can I use it to check job applicants?** No. It must not be used for hiring, credit, tenancy or insurance decisions. Use a provider that complies with the Fair Credit Reporting Act or your local law.

**Can it find email addresses or phone numbers?** No, with one exception: the review analysis can look for a business email published on an agency's own website, when you ask for it. It never guesses an address, and it checks the domain only, not the mailbox.

**Why is the job title missing?** The LinkedIn Actors do not return current job titles. The agent shows a role only when you supplied it or the profile text states it.

**How good is the fit score?** It is an AI model's opinion of a company against the text you wrote. Use it to decide what to read first, not as a fact.

**Can the pain-point analysis read Clutch or G2 reviews?** No. It works on text you have the right to use. For one agency's Clutch reviews, ask the agency finder for a short summary.

**Do I need API keys?** No. Apify signs you in through your browser, and the Actors need no other keys.

## Skills and commands in this plugin

- **linkedin-lookup**: company facts and business fields from LinkedIn links you paste.
- **agency-finder**: Clutch agencies by service and city, with rates, minimum project size, team size and rating.
- **agency-review-analysis**: pain points, strengths and dealbreakers in review text you supply.
- **lead-enrichment**: industry, size, headquarters, a fit score and opener drafts for a list of companies.
- **disposable-email-check**: throwaway email domains in a list.
- **prospecting-cost-estimate**: the Apify cost of any of the above before running it.
- **/b2b-prospecting:prospect-lookup**, **/b2b-prospecting:find-agencies**, **/b2b-prospecting:agency-pain-points**, **/b2b-prospecting:enrich-leads** and **/b2b-prospecting:check-email-domains** commands (Claude Code, Cowork, Gemini CLI, Copilot, Grok Build, OpenCode; without the prefix outside Claude).
- **prospect-list-builder** agent (Claude Code, Cowork, Gemini CLI, Copilot, Grok Build, OpenCode): unattended prospect lists within the budget you approve (USD 3 by default, never above USD 10 without an explicit budget), with a CSV and a Markdown report on disk.

Codex and Hermes Agent load the skills and the prospecting-data server only; there, ask for a prospect list in plain words. In Codex the skills can also be called by name, for example `$agency-finder`.

## Source and support

Source: https://github.com/FuelMyAgent/b2b-prospecting. Changes in each version: [CHANGELOG.md](CHANGELOG.md). Issues and feature requests: https://github.com/FuelMyAgent/b2b-prospecting/issues. The Actors are published on Apify Store under the `muhammadafzal` account.

**Last verified: 2026-12-31.** Every Actor's input schema, output fields, price and README were read that day from the public Apify API. Each Actor was also run once with the inputs this plugin documents, for one row, through Apify's MCP server; all six returned the documented fields. Its installation was not tried in any app. Known gaps: the LinkedIn Actors return no current job title, and much of a profile can be hidden from signed-out visitors; the README of the LinkedIn company Actor is based on 22 company records and one person record; the Clutch Actor documents three directory links, so other cities and services are best pasted from the site; whether Clutch filters in a link are kept, and how Clutch orders its directory, is not documented; the review analysis uses English phrase lists and misses some complaints. The plugin passes the plugin validators of Claude Code 2.1.358 and Hermes Agent 1.0.3.
