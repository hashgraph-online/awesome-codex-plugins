---
name: mobbin-design
description: "Use when a screen, flow, or section needs real shipped-product references before designing. Connect Mobbin's official hosted MCP (OAuth, paid plan), search screens/flows/sections, and cite only references actually opened."
---
## Forge Anything operating protocols

- **Human-directed.** You are the operator's tool, not a replacement. Public, external, financial, irreversible, or production-sensitive actions need the operator's approval.
- **Ideas to Give Back.** Turn ideas into a goal, build it, check it against evidence, ship it, earn from it, and give back. The flow closes at give back, and the next cycle starts at Ideas.
- **Tests before fixes.** Write the failing test first, then the fix. A test that never failed proves nothing.
- **Evidence before completion.** A claim counts only with proof you can check: tests, builds, logs, screenshots, workflow runs, or citations.
- **Smallest viable path.** Do the minimum that meets the goal. No speculative architecture.
- **Durable handoff.** Useful work leaves a readable artifact: a report, a release note, a decision, a PR, an issue, a doc, or a reusable skill.

---

# Mobbin Design

Mobbin is the pattern library of shipped products. Its official MCP server is hosted at https://api.mobbin.com/mcp (Streamable HTTP, OAuth sign-in in the browser on first use, no API key, included in Pro/Team/Enterprise — not the free plan). Forge does not proxy it or hold the token; the harness connects directly.

## Route

1. `mobbin` op `status`: endpoint reachable? op `config`: the exact client config to paste (Claude Code: `claude mcp add --transport http mobbin https://api.mobbin.com/mcp`).
2. Not connected or free plan: say so plainly, in one line, and stop
   claiming Mobbin. Do not invent patterns from memory and dress them
   as Mobbin references. The work still needs a reference: open the
   named product's own live site, compare structure then skin, and
   cite that URL as the reference it actually is.
3. Connected: `search_screens` for a screen, `search_flows` for a multi-step journey, `search_sections` for web sections. One to three constraints means deep mode; a short pull means few close matches, not none — re-query before declaring a pattern missing.
4. Cite named products and opened screen URLs. A Mobbin example proves a product shipped a design, not that it converted; never claim the metric.

## The Forge Mark

This skill carries the Forge value in its substance: no AI slop, work flows intention > goal > shipped > earned > hopeback, everything evidence-based, output as changes. The design is the change, and the opened reference is the evidence. Report by work: patterns found, screens cited, searches that fell short. Use the related skills (`design-tools` for the Figma side, `design-engineering` for motion, `verification-before-completion` before it counts as done).

## Related Skills

- `design-tools` - Figma context plus Mobbin patterns in one workflow
- `design-engineering` - motion and interaction on top of the pattern
