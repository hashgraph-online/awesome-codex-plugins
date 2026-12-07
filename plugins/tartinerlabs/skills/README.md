# business

Business skills — monetisation, pricing, idea validation, reporting, fact-checking, and proposals.

One of the six [Tartiner Labs skill collections](../../README.md). Once the plugin is installed, invoke a skill through your agent's skill or command interface, for example `/business:monetisation` in Claude Code.

## Skills

| Skill | Description |
|-------|-------------|
| [monetisation](skills/monetisation) | Choose how a product earns, with the arithmetic and the tests that confirm or stop it |
| [pricing](skills/pricing) | Set a price, package the plans, and change a price safely |
| [idea-validation](skills/idea-validation) | Check an idea is worth building, with kill criteria set in advance |
| [business-report](skills/business-report) | Turn exports from several systems into one sourced, reconciled report |
| [fact-check](skills/fact-check) | Check a draft's numbers and sources before it goes out |
| [proposal](skills/proposal) | Write or review a client proposal, statement of work, or sponsorship offer |

## Examples

Ask your agent in plain words, or name the skill:

- "How should this app make money?"
- "How much should I charge for the Pro plan?"
- "Is this idea worth building? Who already does it?"
- "Turn these Stripe and analytics exports into last month's report."
- "Fact-check the numbers in this blog post."
- "Write a proposal for this client from my call notes."

## What it runs and sends

- Reads the project, notes, drafts and exported files you point it at. `business-report` can save the report as a file; the other skills answer in the conversation.
- Searches the web and reads public pages: comparable prices, current fees and platform rules, competitors and free alternatives, the sources a draft cites, and a source system's own documentation on how it counts. The search terms go to your agent's web search tool, and pages are fetched from their own sites.
- Runs no commands and has no connection of its own to payment, analytics or store accounts. Figures come from the exports and files you provide; `business-report` uses a connector or command-line tool for those systems only when your agent already has one.

## Installation

**Claude Code**

```bash
claude plugin marketplace add tartinerlabs/skills
claude plugin install business@tartinerlabs
```

**Codex and Cursor:** open this repository in the app and install `business` from the repo marketplace.

**OpenCode** (v2):

```bash
opencode plugin add 'github:tartinerlabs/skills#main::path:plugins/business'
```

**skills.sh**, one skill at a time:

```bash
pnpm dlx skills add tartinerlabs/skills/monetisation
```

The [root README](../../README.md#installation) has the details for every channel.

## Troubleshooting

- **A skill doesn't show up.** Check that the plugin is installed and enabled (`claude plugin list` in Claude Code), then start a new session.
- **Sources show as unverifiable.** `fact-check` and the other skills need web access in your agent. Turn it on, or give the agent the source pages.
- **The report's figures don't match a dashboard.** Systems count differently. `business-report` shows the reconciliation behind every figure; export each source for the same date range and time zone.

## Support

- Questions and bugs: [open an issue](https://github.com/tartinerlabs/skills/issues).
- Security problems: [report a vulnerability privately](https://github.com/tartinerlabs/skills/security/advisories/new).

## Privacy

The plugin collects no data and has no server of its own: no telemetry, no analytics, and nothing stored outside your project. Web searches go through your agent's own search tool, and the files you share stay with your agent.

## License

MIT
