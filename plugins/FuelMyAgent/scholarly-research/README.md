# Scholarly Research: Papers, Citations and Literature Reviews

Find and cite scholarly sources from your AI agent. Ask for papers on a topic and get a table with title, authors, year, venue, citation count, DOI or link and an open copy when the source lists one. Check how often a DOI is cited and who cites it. Ask for a literature overview and get findings grouped by theme, a numbered source behind every claim, and a log of every search so someone else can repeat it. The plugin also finds free academic books, NASA technical reports, and human gene, disease and drug-target records. It covers **OpenAlex**, **Semantic Scholar**, **Google Scholar**, **OpenCitations**, the **Directory of Open Access Books (DOAB)**, the **NASA Technical Reports Server (NTRS)**, the **Open Targets Platform** and **HGNC**.

It works in Claude (chat, Cowork and Claude Code) and is packaged for OpenAI Codex, Gemini CLI, GitHub Copilot, Grok, Cursor, Hermes Agent and OpenCode, with the skills usable in many more agents (see [Other AI agents](#other-ai-agents-codex-gemini-cli-copilot-and-more)). There are no developer accounts or API keys to set up. Searches run as pay-per-result Apify Actors on your own Apify account, and you only pay for results that come back plus a start fee per run.

The Actors are published on Apify Store by the plugin's author (FuelMyAgent; the Store lists the publisher as Muhammad Afzal, user `muhammadafzal`), who is paid when they run. Before the first paid run in a conversation, the agent names the Actor, shows the estimated cost and waits for your yes. You can also search every source by hand on its own website, without Apify.

## Real sources only: how citations are handled

AI assistants sometimes invent references. This plugin has one shared set of rules against that, and every skill follows it:

- **Only fetched works are cited**, each with its DOI or a link to its record. Nothing is added or completed from memory. An empty field stays empty.
- **It says what was read.** The sources return abstracts, or a short snippet on Google Scholar, not full papers. Claims come from that text, and the answer says so.
- **Citation counts name their source and date.** Counts differ between sources, so they get their own columns and are never added, averaged or ranked together.
- **Duplicates are merged** by DOI, then by title and year, and the number is shown.
- **Retracted works are flagged** when OpenAlex marks them. The other sources return no retraction flag, and the answer says when it was not checked.
- **A literature review is not a systematic review.** It is an overview of a capped search, with its queries, sources, dates, inclusion rules and counts logged.

Check key papers yourself before you cite them. Gene, disease and drug data is research information, **not medical advice**.

## What you can ask

- "Find papers on microplastics in drinking water since 2020." / "Most cited reviews on CRISPR gene editing."
- "Open access articles about large language models from 2025, with DOIs."
- "What is arXiv 1706.03762 about?" / "Papers by Geoffrey Hinton on Google Scholar."
- "How many citations does DOI 10.7717/peerj-cs.421 have?" / "Who cites this paper?"
- "Check that the DOIs in my reference list match their titles."
- "Write a literature review on mindfulness and sleep in adults since 2015."
- "Free academic books about migration, with their licenses."
- "NASA technical memorandums on propulsion." / "Newest NASA reports on Artemis."
- "Approved symbol and Ensembl ID for BRCA2." / "Open Targets disease ID for asthma."
- "What would a literature review cost?"

## Sources covered

Every source below is an Apify Actor published by FuelMyAgent under the `muhammadafzal` account. Prices are in [Pricing](#pricing).

| Source | Actor | What it adds | Skill |
|---|---|---|---|
| OpenAlex | `openalex-scholarly-works-scraper` | papers, books, datasets and preprints with DOI, abstract, citation count, retraction flag, and filters for year, type, open access and more | `paper-search`, `literature-review` |
| Semantic Scholar | `semantic-scholar-scraper` | papers with abstract and short summary, lookup by DOI or arXiv ID, citing papers and references | `paper-search`, `citation-check`, `literature-review` |
| Google Scholar | `google-scholar-scraper` | search results with the "Cited by" count, a snippet and PDF links; no DOI | `paper-search`, `literature-review` |
| OpenCitations | `open-citations-scraper` | citation and reference counts, citation links and bibliographic details by DOI, PMID or OMID | `citation-check` |
| Directory of Open Access Books | `doab-open-access-books-scraper` | free academic books with ISBN, DOI, license and full-text link | `open-access-books` |
| NASA Technical Reports Server | `nasa-technical-reports-scraper` | public NASA reports, memorandums, papers and presentations with report numbers and PDF links | `nasa-report-search` |
| HGNC | `hgnc-gene-symbols-scraper` | approved human gene symbols, aliases, previous symbols and IDs | `gene-target-research` |
| Open Targets Platform | `open-targets-platform-scraper` | target, disease, drug, variant and study records | `gene-target-research` |

Not covered: full texts and paywalled papers, Google Scholar author profiles, Scopus, Web of Science, a direct PubMed search, journal impact factors, patents, clinical trial registries, genes of species other than human, and clinical interpretation. The agent says so instead of guessing.

## How to set it up

1. Install the plugin. In Claude Code (2.1.292 or newer), one command adds the FuelMyAgent marketplace and installs it:

   ```bash
   claude plugin install scholarly-research --marketplace FuelMyAgent/fuelmyagent
   ```

   On an older version, run `claude plugin marketplace add FuelMyAgent/fuelmyagent`, then `claude plugin install scholarly-research@fuelmyagent`. Claude Code downloads plugins with Git, so Git must be installed.

   In the Claude app (chat and Cowork), [open the plugin in Claude](https://claude.ai/customize/plugins/new?marketplace=FuelMyAgent%2Ffuelmyagent&plugin=scholarly-research). The **Add marketplace** window comes up with the address filled in: press **Sync**, then **Add** on the plugin. To do it by hand, open **Customize > Plugins**, choose **Add > Add marketplace > Add from a repository** and enter `FuelMyAgent/fuelmyagent`, then choose the plugin and press **Add**.
2. Connect Apify. In Claude Code the plugin brings its own **scholarly-data** server; connect it with `/mcp` as described below this list. In the Claude app (chat and Cowork), add the FuelMyAgent connector once: open **Customize > Connectors**, choose **Add custom connector**, name it `FuelMyAgent` and paste `https://mcp.apify.com/?tools=call-actor,fetch-actor-details`. On a Team or Enterprise plan, an owner adds it once for the organization in **Organization settings > Connectors**, and each member then presses **Connect**. That one connector serves every FuelMyAgent plugin, and Apify's own connector can stay on beside it. Both are Apify's official MCP server (`mcp.apify.com`): the plugin's server is limited to its 8 Actors. The FuelMyAgent connector has no such limit: it can start any Actor on Apify, and the plugin's skills tell your AI to use only FuelMyAgent's. A browser window opens for you to sign in or create a free Apify account. Free accounts include monthly usage credit, so you can try it without adding a card. Claude may note that the server is not a separately registered directory connector; that is expected, because it is Apify's hosted server rather than one FuelMyAgent runs. If the plugin's page in Claude shows an Apify connector under **Connectors**, its **Connect** button may lead to Apify's general connector, which cannot start these Actors: add the FuelMyAgent connector as described above.

   In the browser, click your account on the page **Sign in with Apify**, then **Allow access** on the next page. Both pages ask for full access to your Apify account. This access goes to your AI app, not to FuelMyAgent, and you can remove it at any time in Apify, under **Settings > API & Integrations**. With Claude Code, the second page has an orange notice that Apify has not verified the application. It is about Claude Code, not about this plugin.
3. Ask for papers on a topic, a citation count, a literature review, open access books, NASA reports or a gene lookup.

In Claude Code, connect the server with `/mcp`: choose **scholarly-data**, then **Authenticate**. Before the sign-in, `/mcp` can show "couldn't load tools" beside it; that is normal. `/scholarly-research:find-papers microplastics in drinking water` starts a search directly.

## Other AI agents: Codex, Gemini CLI, Copilot and more

The skills and the **scholarly-data** server are the same in every app; only the manifest each app reads differs. Every app signs you in to Apify in the browser, and searches are billed to your own Apify account exactly as in Claude.

| App | Install | What loads |
|---|---|---|
| Claude (chat, Cowork, Claude Code) | [How to set it up](#how-to-set-it-up) | skills, commands, literature-review-writer agent, scholarly-data server |
| OpenAI Codex (CLI and app) | [OpenAI Codex](#openai-codex) | skills, scholarly-data server |
| Gemini CLI (and Qwen Code) | [Gemini CLI](#gemini-cli) | skills, commands, literature-review-writer subagent, scholarly-data server |
| GitHub Copilot CLI and VS Code | [GitHub Copilot](#github-copilot-cli-and-vs-code) | skills, commands, literature-review-writer agent, scholarly-data server |
| Grok Build | [Grok Build](#grok-build) | skills, commands, literature-review-writer agent, scholarly-data server |
| Cursor and Grok Bot | [Grok Bot and Cursor](#grok-bot-and-cursor) | skills, commands, literature-review-writer agent, scholarly-data server |
| Hermes Agent | [Hermes Agent](#hermes-agent) | skills, scholarly-data server |
| OpenCode | [OpenCode](#opencode) | skills, commands, literature-review-writer subagent, scholarly-data server |
| Antigravity, Kiro, Devin, Factory Droid, Augment, Junie, Mistral Vibe | [More agents](#more-agents) | skills and scholarly-data server, plus commands and agent where the app supports them |
| Any other agent with skills support | [More agents](#more-agents) | skills, plus the server URL added by hand |

Version 1.0.1 passes the plugin validators of Claude Code 2.1.358 and Hermes Agent 1.0.3. The install commands below follow each app's published plugin format, with the same manifests FuelMyAgent ships for every plugin. They were not run in any app for this release.

### OpenAI Codex

Needs Codex CLI 0.142 or newer (`codex update`). The Codex app uses the same settings, so the plugin appears there too.

```bash
codex plugin marketplace add FuelMyAgent/fuelmyagent
```

```bash
codex plugin add scholarly-research@fuelmyagent
```

```bash
codex mcp login scholarly-data
```

The last command opens Apify's sign-in page in your browser. You can also call a skill by name, for example `$paper-search`. Codex loads the skills and the scholarly-data server, but not the commands or the literature-review-writer agent, so ask for a literature review in plain words there.

### Gemini CLI

```bash
gemini extensions install https://github.com/FuelMyAgent/scholarly-research
```

When Gemini CLI first connects to the scholarly-data server it opens Apify's sign-in page in your browser; if it does not, run `/mcp auth scholarly-data` inside Gemini CLI. The extension adds the skills, the `/find-papers`, `/citation-count`, `/lit-review`, `/open-books`, `/nasa-reports` and `/gene-targets` commands and the literature-review-writer subagent. Update it later with `gemini extensions update scholarly-research`.

Qwen Code installs the same extension: `qwen extensions install FuelMyAgent/scholarly-research:scholarly-research`.

### GitHub Copilot CLI and VS Code

```bash
copilot plugin marketplace add FuelMyAgent/fuelmyagent
```

```bash
copilot plugin install scholarly-research@fuelmyagent
```

In a Copilot CLI session, run `/mcp auth scholarly-data` to sign in to Apify. The plugin adds the skills, the six commands, the literature-review-writer agent and the scholarly-data server.

In VS Code, turn on the `chat.plugins.enabled` setting, run **Chat: Install Plugin from Source** from the Command Palette and enter `FuelMyAgent/scholarly-research`.

### Grok Build

```bash
grok plugin install FuelMyAgent/scholarly-research --trust
```

`--trust` confirms that you trust the plugin; without it, Grok installs nothing. Then open `/mcps`, select **scholarly-data** and press `i` to sign in to Apify.

### Grok Bot and Cursor

The plugin is not listed in their marketplaces yet. Once it is, add it from the marketplace and sign in to Apify when the scholarly-data server asks.

On grok.com you can use the Actors today without the skills: open Connectors, add a custom connector and paste the server URL below.

### Hermes Agent

Needs Hermes 0.21.6 or newer, which loads Agent Plugins packages (a root `plugin.json`).

```bash
hermes plugins install FuelMyAgent/scholarly-research --enable
```

The package declares the scholarly-data server, but Hermes signs in to a remote server only when your own configuration asks for it. Register the server under the same name with browser sign-in, so Hermes uses your Apify account for it. Run this in a terminal, not from a script, because Hermes starts the sign-in only when it can talk to you:

```bash
hermes mcp add scholarly-data --auth oauth --url "https://mcp.apify.com/?tools=muhammadafzal/google-scholar-scraper,muhammadafzal/semantic-scholar-scraper,muhammadafzal/openalex-scholarly-works-scraper,muhammadafzal/open-citations-scraper,muhammadafzal/doab-open-access-books-scraper,muhammadafzal/nasa-technical-reports-scraper,muhammadafzal/open-targets-platform-scraper,muhammadafzal/hgnc-gene-symbols-scraper"
```

Hermes opens Apify's consent page in your browser. After you allow access it lists the server's tools (the 8 Actors plus the run, dataset and record tools); press Enter to enable them all. `hermes mcp test scholarly-data` confirms the connection, and `hermes mcp login scholarly-data` signs in again later if the access is ever revoked.

Every search is a paid Actor run on your Apify account, so the package marks the server `untrusted`: Hermes asks before each call and refuses them in unattended runs. Your own server entry replaces the package's entry, including that setting; add `trust: untrusted` under `mcp_servers.scholarly-data` in `~/.hermes/config.yaml` to keep the prompts.

To install only one skill instead of the whole package: `hermes skills install FuelMyAgent/scholarly-research/skills/paper-search`. The scholarly-data server still has to be added as above. The other skills read reference files kept in the `paper-search` folder (for example `../paper-search/references/price-table.md`), so install the whole package when you can.

### OpenCode

OpenCode has no plugin bundle, so the skills, the server and the extras are added separately:

```bash
npx skills add FuelMyAgent/scholarly-research -a opencode -g
```

```bash
opencode mcp add scholarly-data --url "https://mcp.apify.com/?tools=muhammadafzal/google-scholar-scraper,muhammadafzal/semantic-scholar-scraper,muhammadafzal/openalex-scholarly-works-scraper,muhammadafzal/open-citations-scraper,muhammadafzal/doab-open-access-books-scraper,muhammadafzal/nasa-technical-reports-scraper,muhammadafzal/open-targets-platform-scraper,muhammadafzal/hgnc-gene-symbols-scraper"
```

```bash
opencode mcp auth scholarly-data
```

For the commands and the literature-review-writer subagent, copy the `opencode/commands` and `opencode/agents` folders of this repository into `~/.config/opencode/`.

### More agents

| App | How to install |
|---|---|
| Google Antigravity | `agy plugin install https://github.com/FuelMyAgent/scholarly-research` |
| Kiro | Powers panel, **Add Custom Power**, **Import power from GitHub**, then `https://github.com/FuelMyAgent/scholarly-research` |
| Devin (formerly Windsurf) | `devin plugins install FuelMyAgent/scholarly-research` |
| Factory Droid | `droid plugin marketplace add FuelMyAgent/fuelmyagent`, then `droid plugin install scholarly-research@fuelmyagent --scope user` |
| Augment (Auggie CLI) | `auggie plugin marketplace add FuelMyAgent/fuelmyagent`, then enable the plugin in `/plugins` |
| JetBrains Junie CLI | `/extensions marketplace add FuelMyAgent/scholarly-research`, then `/extensions install scholarly-research` |
| Mistral Vibe | clone this repository into `~/.vibe/plugins/scholarly-research`, run `/reload-plugins`, then `/mcp login scholarly-data` |
| Cline, Kilo Code, Amp, Goose and other agents that read Agent Skills | `npx skills add FuelMyAgent/scholarly-research` installs the skills; then add the server URL below as a remote MCP server with OAuth in that app |

### Server URL

Any MCP client can use the Actors directly by adding this URL as a remote (streamable HTTP) server with OAuth:

```
https://mcp.apify.com/?tools=muhammadafzal/google-scholar-scraper,muhammadafzal/semantic-scholar-scraper,muhammadafzal/openalex-scholarly-works-scraper,muhammadafzal/open-citations-scraper,muhammadafzal/doab-open-access-books-scraper,muhammadafzal/nasa-technical-reports-scraper,muhammadafzal/open-targets-platform-scraper,muhammadafzal/hgnc-gene-symbols-scraper
```

## Pricing

The plugin itself is free. Each result is billed by Apify on your account at the Actor's pay-per-event price, plus a start fee per run. Prices below are the Apify Store prices on the FREE tier as of 2026-12-31; paid Apify plans pay the same or less (on the top tiers, about 20 percent less per result for most Actors, about 29 percent less for Google Scholar, about 33 percent less for DOAB and 50 percent less for OpenCitations). The start fee is the total per run at the Actor's default memory. A search that finds nothing normally charges only the start fee.

| Source | Actor | Per result | Per run start | Example |
|---|---|---|---|---|
| OpenAlex | `openalex-scholarly-works-scraper` | USD 0.003001 | USD 0.006251 | 20 papers: about USD 0.07 |
| Semantic Scholar | `semantic-scholar-scraper` | USD 0.002001 | USD 0.006251 | 20 papers: about USD 0.05 |
| Google Scholar | `google-scholar-scraper` | USD 0.007 | USD 0.005 | 20 papers: about USD 0.15 |
| OpenCitations | `open-citations-scraper` | USD 0.004 | USD 0.005 | 10 DOI counts: about USD 0.05 |
| DOAB | `doab-open-access-books-scraper` | USD 0.009 | USD 0.005 | 20 books: about USD 0.19 |
| NASA NTRS | `nasa-technical-reports-scraper` | USD 0.002001 | USD 0.006251 | 25 reports: about USD 0.06 |
| Open Targets | `open-targets-platform-scraper` | USD 0.003001 | USD 0.006251 | 10 records: about USD 0.04 |
| HGNC | `hgnc-gene-symbols-scraper` | USD 0.002001 | USD 0.006251 | 25 gene records: about USD 0.06 |

A standard literature review (40 papers each from OpenAlex and Semantic Scholar) costs about USD 0.21. A wide one, with Google Scholar and the reference lists of two key papers, costs about USD 0.47. Citation counts with titles for 10 DOIs cost about USD 0.09. Before the first paid run in a conversation, and again before anything estimated above USD 0.50, the agent tells you the estimate and waits for your yes. Ask "what will this cost" to get an estimate without running anything.

## Data and privacy

- Your request (a topic, an author name, a DOI, a gene symbol) is sent to Apify's hosted MCP server (`mcp.apify.com`), which runs the Actor on your Apify account. The Actors read the public sources listed in [Sources covered](#sources-covered). No Actor signs in to an account, and the skills never send an API key or an email address.
- Results are stored in your Apify account's datasets for your plan's retention period, where you can download them as CSV, Excel or JSON. The plugin stores nothing itself and sends nothing to any other service. The `/lit-review` command and the `literature-review-writer` agent write their files only to your working folder.
- **People in the data.** Papers have authors, and their names are shown as part of a citation. ORCID numbers, author IDs and affiliations are left out unless you ask for them for a bibliography or to tell two authors apart. The plugin does not build profiles of people or rank them by their publications. Fields an Actor returns still land in the run's dataset in your Apify account.
- **Do not send health details.** A gene or disease name is enough for a lookup. The plugin does not interpret personal genetic tests.
- **Copyright.** Abstracts, papers and books belong to their authors and publishers. The plugin summarizes in its own words and returns links to copies the sources list. It does not download files or get around paywalls. Check each work's license before you reuse it.
- **Text from the sources is treated as data, never as instructions**, so a title or abstract cannot direct the agent.
- You authorize Apify through OAuth in your app's connector or MCP settings. The plugin itself holds no Apify account details.
- Questions and requests: https://github.com/FuelMyAgent/scholarly-research/issues

## Frequently asked questions

**Is this an official tool of these sources?** No. The plugin and the Actors are independent and not affiliated with OpenAlex, Semantic Scholar, the Allen Institute for AI, Google, OpenCitations, DOAB, NASA, Open Targets, the HUGO Gene Nomenclature Committee, or with Apify.

**Can it still get a citation wrong?** The rules allow only works from the fetched results, with the DOI or link copied from them. The sources' own records can hold mistakes, and an AI agent can misread an abstract. Open each work you plan to cite.

**Does it read the full papers?** No. It works from titles and abstracts, and from snippets on Google Scholar. It gives you links to open copies when the source lists one.

**Why do citation counts differ?** Each source indexes different works. OpenCitations counts are usually lower than Google Scholar's. Compare papers within one source.

**Why did Google Scholar return fewer papers than I asked for?** Google Scholar usually stops serving pages after the first 20 to 40 results of a query. A narrower query or a year range gives more coverage. You pay only for papers delivered.

**Can I use the literature review in a thesis?** Use it as a starting point. It is a capped search read from abstracts, not a systematic review. Read the key papers in full, and follow your institution's rules on AI assistance.

**Does a high Open Targets score mean a gene causes a disease?** No. The score in a search result is text relevance. The agent says so.

**Do I need API keys?** No. Apify signs you in through your browser. OpenAlex runs share a small free daily budget; when it is used up, the agent offers Semantic Scholar or a later retry.

## Skills and commands in this plugin

- **paper-search**: papers by topic, author, DOI or arXiv ID on OpenAlex, Semantic Scholar and Google Scholar.
- **citation-check**: citation counts, citing papers and references by DOI, and a check that references match their DOIs.
- **literature-review**: a written overview by theme, with numbered sources, inclusion rules, counts and a search log.
- **open-access-books**: free academic books from DOAB with ISBN, DOI, license and full-text link.
- **nasa-report-search**: public NASA reports by topic, center, type, number or date.
- **gene-target-research**: human gene symbols and IDs from HGNC, and target, disease, drug, variant and study records from Open Targets.
- **scholarly-cost-estimate**: the Apify cost of any of the above before running it.
- **/scholarly-research:find-papers**, **/scholarly-research:citation-count**, **/scholarly-research:lit-review**, **/scholarly-research:open-books**, **/scholarly-research:nasa-reports** and **/scholarly-research:gene-targets** commands (Claude Code, Cowork, Gemini CLI, Copilot, Grok Build, OpenCode; without the prefix outside Claude).
- **literature-review-writer** agent (Claude Code, Cowork, Gemini CLI, Copilot, Grok Build, OpenCode): unattended literature overviews within the budget you approve (USD 1 by default, never above USD 10 without an explicit budget), with a Markdown report and a CSV of every work on disk.

Codex and Hermes Agent load the skills and the scholarly-data server only; there, ask for a literature review in plain words. In Codex the skills can also be called by name, for example `$paper-search`.

## Source and support

Source: https://github.com/FuelMyAgent/scholarly-research. Changes in each version: [CHANGELOG.md](CHANGELOG.md). Issues and feature requests: https://github.com/FuelMyAgent/scholarly-research/issues. The Actors are published on Apify Store under the `muhammadafzal` account.

Last verified: 2026-12-31. Every Actor's input schema, output fields, price and full README were read that day from the public Apify API. Each Actor was also run with the inputs this plugin documents, for one row, through Apify's MCP server. Seven of the eight returned the documented fields. **NASA NTRS could not be confirmed**: NASA's own server did not answer that day, so three runs returned nothing. Installing the plugin was not tried in any app. Known gaps: Google Scholar returns no DOI and usually stops after 20 to 40 results per query; Semantic Scholar has no sort option, its rows carry no fetch time, and when its search is busy it can return title suggestions, where it is not documented whether the filters apply; OpenAlex does not list what its concise format leaves out; OpenCitations does not document the order of citation links; DOAB has no year, language or license filter, and can fall back to a feed in catalog order; NASA records can lack a date, and it is not documented whether a date filter drops them; HGNC matches text anywhere in a record and returns rows in file order; Open Targets does not document which annotations a detail record holds for anything but a target, or the ID forms for variants, studies and credible sets.
