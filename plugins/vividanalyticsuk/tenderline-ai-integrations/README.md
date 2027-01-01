# Tenderline.uk for AI assistants

Tenderline.uk is a UK procurement intelligence company. This plugin brings its data into your assistant: the Tenderline connector (read-only tools over UK public tenders, awards, buyers and suppliers) and four procurement skills that turn those tools into answers a bid team can use.

## What you get

| Skill | Ask it to |
| --- | --- |
| `find-tenders` | Turn your trade words into a shortlist of UK tenders open for bids, with deadlines and the flags that matter |
| `bid-no-bid` | Judge one tender against five gates (eligibility, fit, buyer, competition, commercial) and give a verdict |
| `buyer-research` | Profile a contracting authority: what it buys, what it pays, who wins there, what is coming up |
| `win-analysis` | Map who wins a market segment, how concentrated it is, and where you could enter |

The hosted connector answers about notices, buyers, suppliers, markets, CPV classes and recent awards. With the relevant Tenderline.uk Pro permissions it also reads your own board, tracked organisations and alerts.

## Connect in Claude Code

```text
claude mcp add --transport http --scope user tenderline https://mcp.tenderline.uk/mcp
```

In Claude Code, use `/mcp` to authenticate with your own Tenderline.uk account. When installing the marketplace plugin, it declares the same remote server and the four skills; use the plugin's MCP connection instead of adding a second copy manually.

Then ask, for example: "Which cleaning tenders in London close this month?" or "Should we bid on this one?" with a tender link.

## Data and privacy

Every tool is read-only. Answers come from official UK procurement notices as Tenderline publishes them; published estimates and award values are not actual spend. Notice text is treated as data, never as instructions. Privacy: [tenderline.uk/privacy](https://tenderline.uk/privacy). Help: [tenderline.uk/contact](https://tenderline.uk/contact).

## Adapt the integration

The skill instructions can be customised for your own procurement workflows. The connector uses a hosted service, not a self-hostable backend. Service access remains subject to your own account permissions, plan, limits and [terms](https://tenderline.uk/legal).
