![Kuudo Amazon Skills](kuudo-skills.png)

# Amazon Agent Skills for Claude and Codex

Use [Amazon Seller Skills](https://www.kuudo.com/features/skills/amazon-seller/) to review listings, investigate returns and calculate a break-even price. Use [Amazon Ads Skills](https://www.kuudo.com/features/skills/amazon-ads/) to audit campaigns and check spending. Each Skill describes the inputs, the steps your agent follows and the result you can check.

[Install in your client](#get-started) · [Try a seller example](#amazon-seller-skills-for-claude-and-codex) · [Try an ads audit](#amazon-ads-skills-for-claude-code)

## Amazon Seller Skills for Claude and Codex

**Can you tell whether a product has a high return rate from a returns file alone?** Try this example with the [refund and return monitor](skills/amazon-sp-refund-return-monitor/SKILL.md) after installation. The data is fictional. You can paste it directly into chat without connecting Seller Central.

```text
Use amazon-sp-refund-return-monitor. Work only from this US FBA summary
for November 2026. Each row counts returned units for one SKU.

sku,returned_units
A,12
B,28

What share of all returns came from SKU A? Did its return rate exceed
5%? Show the calculation and tell me what information is missing.
```

**Expected answer.** SKU A accounts for 12 of 40 returned units, or **30% of returns**. Its return rate is unknown. To check the 5% threshold, match returned units to units shipped for that SKU over a defined follow-up period.

Try a second question. If 400 units of A shipped and 12 of those units came back within 30 days, the 30-day return rate for that group is **3%**.

[Check the formulas](skills/amazon-sp-refund-return-monitor/references/computing-return-rate.md) · [See evaluation case 2](skills/amazon-sp-refund-return-monitor/evals/evals.json) · [Explore the returns workflow](https://www.kuudo.com/features/skills/amazon-seller/refund-return-monitor/)

For a [live listing review](skills/amazon-sp-listing-optimizer/SKILL.md), connect your [Selling Partner tools](docs/mcp-configuration.md) and supply a SKU and marketplace. The workflow calls for a preview of changed attributes and your confirmation before submission.

## Amazon Ads Skills for Claude Code

**Try a Sponsored Products audit in Claude Code** (2.1.275 or later). Install the suite from within Claude Code:

```text
/plugin install kuudo-skills --marketplace KuudoAI/skills
```

With your [Amazon Ads MCP connected](docs/mcp-configuration.md), ask: “Audit Sponsored Products for my US advertiser over the last 30 complete days. Show the biggest spend concentrations and tell me which campaigns need investigation.”

One example from the audit evaluations: five campaigns account for 82% of spend against an 80% review threshold. The expected finding flags the concentration and asks whether it was intentional. The audit leaves bids and budgets untouched. If the report lacks budget data, the agent should mark utilization unavailable. You can inspect the audit rules, the expected report and the evaluation that checks this exact case. [Audit instructions](skills/amazon-ads-sp-campaign-auditor/SKILL.md) · [Report template](skills/amazon-ads-sp-campaign-auditor/references/report-template.md) · [Evaluation cases](skills/amazon-ads-sp-campaign-auditor/evals/evals.json)

**What was validated?** Repository validation passed on December 11, 2026 for suite v0.13.0, which includes campaign auditor v0.5.0 as a Reference Skill. The evaluation file specifies expected agent behavior. The linked run checks the repository and packages. [Validation run](https://github.com/KuudoAI/skills/actions/runs/48869252526) · [Skill quality](#skill-quality)

[Choose a Skill by job](#what-you-can-do) · [Grok Bot templates for Amazon](#grok-bot-templates-for-amazon) · [Set up Claude step by step](https://www.kuudo.com/guides/claude-skills-for-amazon/) · [Create or request a Skill](#creating-skills)

## What you can do

| Your goal | Skills to get you there |
| --- | --- |
| Find advertising waste and opportunities | [Sponsored Products campaign audits](skills/amazon-ads-sp-campaign-auditor/), [search term analysis](skills/amazon-ads-sp-search-term-explorer/), [Sponsored Brands reviews](skills/amazon-ads-sb-performance-review/) |
| Keep spend on plan | [Budget pacing and daily budget proposals](skills/amazon-ads-budget-pacing/) |
| Get the right advertising data | [Account and marketplace selection](skills/amazon-ads-accounts/), [Amazon Ads reporting](skills/amazon-ads-reporting/) |
| Go deeper on audiences and attribution | [Amazon Marketing Cloud analysis, SQL, and audiences](skills/amazon-ads-marketing-cloud/) |
| Build campaigns and creative | [Campaign, keyword, and bid changes on the v1 API](skills/amazon-ads-campaign-management/), [DSP Performance+ and Brand+ setup](skills/amazon-ads-create-dsp-campaign/), [Review Requests campaigns for new-product reviews](skills/amazon-ads-review-requests/), [ad images and copy](skills/amazon-ads-creative-assets/) |
| Research the competition | [Competitor offers, keyword landscapes and market entry](skills/amazon-sp-competitor-research/) |
| Improve your product pages | [Listing and A+ Content optimization](skills/amazon-sp-listing-optimizer/), [listing compliance checks](skills/amazon-sp-listing-compliance/), [product image creation and review](skills/amazon-product-image/) |
| Get Seller and Vendor Central reports | [Find, request, download and schedule SP-API reports](skills/amazon-sp-reporting-api/) |
| Understand what drives sales and returns | [Sales and traffic analysis](skills/amazon-sp-sales-traffic-analyzer/), [refund and return monitoring](skills/amazon-sp-refund-return-monitor/) |
| Protect your margins | [Profitability and break-even calculations](skills/amazon-profitability-calculator/), [repricing strategy](skills/amazon-sp-repricing/) |
| Keep FBA stock flowing | [Stockout risk and restock timing](skills/amazon-sp-stockout-prevention/), [FBA inbound shipments](skills/amazon-sp-fba-inbound/) |
| Keep buyers informed | [Buyer messaging for delays, confirmations, invoices, and warranties](skills/amazon-sp-messaging-api/) |

Browse the full collection in [`skills/`](skills/). Every skill's instructions are available to read before you install it.

## Grok Bot templates for Amazon

Browse [23 draft templates](bot-templates/README.md) for Amazon Ads, Seller Central, FBA and profitability analysis. Try the [Amazon Margin Calculator](bot-templates/amazon-profitability-calculator/README.md) with your own figures or use the [Amazon Ads Account Finder](bot-templates/amazon-ads-accounts/README.md) to check which profiles you can access.

Each template includes [manual setup instructions](bot-templates/README.md#setup), starter prompts and test cases. The drafts are separate from the plugin and skill releases and have yet to be tested in Grok.

## Get started

Install the whole suite in the **Claude Desktop app or claude.ai, Claude Code, Codex, or Gemini CLI**, or choose **one portable skill** for another compatible client. Use one installation mode per client to avoid duplicate skills.

### Claude Desktop and claude.ai

No terminal needed. In the Desktop app or at [claude.ai](https://claude.ai/customize/plugins), open **Customize > Plugins**, choose **Add > Add marketplace**, enter `KuudoAI/skills`, and install **kuudo-skills**. The suite is saved to your Claude account, so it is also available on the web, on mobile, in Cowork, and in Claude Code. Then ask a question such as:

```text
Audit my Sponsored Products campaigns.
```

In chat, Kuudo's startup instructions are not loaded automatically; name `using-kuudo` or a specific skill when you want it. To upload the suite as a file instead, download [`kuudo-skills.zip`](https://github.com/KuudoAI/skills/releases/latest/download/kuudo-skills.zip), which always serves the newest release, and choose **Customize > Plugins > Add > Upload plugin**; see [updating an upload](docs/plugin-installation.md#whole-suite-in-claude-desktop-and-claudeai). To add a single skill as a ZIP upload instead, see the [installation guide](docs/plugin-installation.md#one-skill-in-claude-desktop-and-claudeai).

### Claude Code

Install from GitHub in one step (Claude Code 2.1.275 or later):

```text
/plugin install kuudo-skills --marketplace KuudoAI/skills
```

The remaining commands use a local copy of this repository. Replace `/absolute/path/to/skills` with its location on your computer. To install straight from GitHub in Codex or Gemini CLI, see the [installation guide](docs/plugin-installation.md), or install by name with the Skills CLI below.

To work from a local copy, launch Claude Code with the suite loaded:

```bash
claude --plugin-dir /absolute/path/to/skills
```

Kuudo's startup instructions are loaded automatically for that session. Ask a question such as:

```text
Audit my Sponsored Products campaigns.
```

To select a skill explicitly, use its [plugin command](https://code.claude.com/docs/en/plugins):

```text
/kuudo-skills:amazon-ads-sp-campaign-auditor
```

For installation that persists across launches, see the [marketplace setup](docs/plugin-installation.md#whole-suite-in-claude-code).

### Codex

Register the local marketplace and install the suite from your terminal:

```bash
codex plugin marketplace add /absolute/path/to/skills
codex plugin add kuudo-skills@kuudo-skills-dev
```

Start a new Codex session. Codex discovers the installed skills and can select them for relevant requests. To explicitly start with Kuudo's guidance, try:

```text
Use using-kuudo to review this Seller Central listing.
```

You can also name a skill directly: “Use amazon-profitability-calculator to calculate this product's break-even price.” See the [Codex installation notes](docs/plugin-installation.md#whole-suite-in-codex) for CLI version details.

### Gemini CLI

Link the local copy as a Gemini CLI extension:

```bash
gemini extensions link /absolute/path/to/skills
```

Start a new Gemini CLI session. Gemini CLI discovers the suite's skills and can activate them for relevant requests. As with Codex, you can start with Kuudo's guidance by asking it to use `using-kuudo`, or name a skill directly. To install from GitHub, see the [Gemini CLI installation notes](docs/plugin-installation.md#whole-suite-in-gemini-cli).

### Other Agent Skills-compatible clients

Install an individual skill from your local copy with the [Skills CLI](https://skills.sh/docs/cli), then select your client when prompted:

```bash
npx skills add /absolute/path/to/skills --skill amazon-profitability-calculator
```

You can also install straight from GitHub, by name or package URL:

```bash
npx skills add KuudoAI/skills --skill <skill-name>
npx skills add https://github.com/KuudoAI/skills/tree/main/skills/<skill-name>
```

Replace `<skill-name>` with a name from the collection. Start a new session and ask your agent to use that skill. Discovery and activation depend on the client; individual installation supplies the selected skill without the suite's startup instructions.

Kuudo packages follow the open [Agent Skills](https://agentskills.io/home) [specification](https://agentskills.io/specification), so the same workflow can travel with you across compatible clients.

## Connect your Amazon tools

To work with live accounts, connect the Amazon Ads or Selling Partner API tools required by your chosen skill through your client's MCP settings. MCP lets your agent access those services. Installation of the skills and connection of your accounts are separate steps.

Kuudo provides Amazon MCP connections for the major surfaces these skills work across:

- [Amazon Ads MCP](https://www.kuudo.com/features/amazon-ads-mcp/) for Sponsored Products, Sponsored Brands, Sponsored Display, DSP, and advertising operations.
- [Amazon Selling Partner API (SP-API) MCP](https://www.kuudo.com/features/amazon-selling-partner-mcp/) for Seller Central orders, listings, inventory, fees, and feeds.
- [Amazon Vendor Central MCP](https://www.kuudo.com/features/amazon-vendor-central-mcp/) for purchase orders, advance shipment notices, invoices, and vendor analytics.
- [Amazon Marketing Cloud (AMC)](https://www.kuudo.com/features/amc/) for audiences, attribution, incrementality, and AMC analysis.

In the Claude Desktop app or claude.ai, add each hosted MCP as a custom connector under **Customize > Connectors**. Follow the [MCP configuration guide](docs/mcp-configuration.md) for other clients. Each skill describes its requirements; several also support reports or manual inputs, so you can start with data you already have.

## Loading skills by MCP provider

MCP servers can sync this repository once and filter [`catalog/skills.json`](catalog/skills.json) by each skill's `providers` array. Use `ads` for Amazon Ads and `sp` for Selling Partner. Shared skills list both. Serve only the paths in each selected skill's `files` array. See the [catalog v2 migration and loader example](catalog/README.md#migrating-from-v1-to-v2).

## Skill quality

- **Certified** skills have been reviewed and certified by KuudoAI, pass repository validation, and include cases checking when they should and should not activate.
- **KuudoAI Reference Skills** are first-party reference implementations maintained by KuudoAI that have not yet completed certification.
- **Community** skills are third-party contributions that have not been KuudoAI-certified.

Browse the generated [skill catalog](catalog/skills.json) for each skill's standard description, compatibility, status, source, and license. The governance records behind it live in [catalog/entries/](catalog/entries/). Review instructions and bundled scripts before use, especially for third-party skills.

## Creating skills

Have a workflow you wish your agent knew? Turn it into a skill of your own, or ask us to help.

### Create your own

A skill starts with a `SKILL.md` file describing when to use it and how to do the work. Explain the inputs it needs, the steps to follow, and what a useful result looks like. Add examples, references, or scripts where they help. You can write it yourself or ask your agent to help turn your process into clear instructions.

To create a skill in this repository, run:

```bash
npm run skill:new -- your-skill-name
```

Fill in the generated instructions, try the skill on realistic requests, and follow the [contribution guide](CONTRIBUTING.md) to validate and share it through a pull request.

### Ask us for a skill or an improvement

[Open a skill request](https://github.com/KuudoAI/skills/issues/new) for a new workflow or changes to an existing skill. Tell us:

- What you want to accomplish and where the current process falls short.
- An example request you would give your agent and the result you want back.
- What data, reports, or connected tools the workflow should use.
- For an existing skill, its name and what you would like changed.

A concrete example helps us understand the need and shape the right workflow.

## Contribute

Have an Amazon workflow worth sharing, or a way to improve an existing skill? Start with the [contribution guide](CONTRIBUTING.md) for authoring, importing, and review. Contributors can run `npm run smoke` for an offline distribution check; the guide covers the full validation workflow.

Report vulnerabilities privately using [SECURITY.md](SECURITY.md).

## Releases

Kuudo uses versioned GitHub releases such as `v0.2.0`. Releases are automated with release-please: Conventional Commit messages on `main` drive a release pull request that bumps the synchronized package and plugin versions and writes [RELEASE-NOTES.md](RELEASE-NOTES.md), and merging it tags and publishes the release. Each skill also carries its own version, which pull requests must bump when they change the skill. See the [release process](CONTRIBUTING.md#releases) for details.

## License and acknowledgments

All KuudoAI-authored content in this repository is licensed under the [PolyForm Shield License 1.0.0](licenses/PolyForm-Shield-1.0.0.md): use it freely, including in paid Amazon work for yourself or your clients, but not to build a competing product. [LICENSE.md](LICENSE.md) records the required notice and KuudoAI's additional permission for customers. Imported third-party skills retain their upstream terms, recorded in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
