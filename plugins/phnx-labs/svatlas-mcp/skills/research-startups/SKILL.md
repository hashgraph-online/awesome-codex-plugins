---
name: research-startups
description: Research AI startups, founders, investors, and funding with the Silicon Valley Atlas directory. Use when someone asks who is building something, wants a market map of a sector, asks about a startup's funding, investors, or founders, asks about an investment firm or one of its partners, or wants recent announcements from companies they track.
---

# Research startups and founders

Connect the hosted SV Atlas MCP server at `https://svatlas.io/mcp` and sign in
with your existing Atlas Google account before using these tools. Never ask
for a password or token in chat. If the server is unavailable or sign-in is
required, explain how to connect and stop; do not invent results. Tool names
may have a client-specific prefix; use the connected server's tool catalog.
Search and product matching use the account's monthly quota; other reads do
not.

For OpenClaw, configure the connection once with
`openclaw mcp set svatlas '{"url":"https://svatlas.io/mcp","transport":"streamable-http","auth":"oauth"}'`,
then `openclaw mcp login svatlas`. Installing this skill does not connect the
server. Ask before creating or changing outreach lists.

- **Who is building X:** `search_companies` with the problem, buyer, or
  technology in plain words. Use `program` to stay within one accelerator.
  For a full sector or a whole list, use `export_companies` and page through.
- **One company:** `get_company` with the slug. Report stage, team size,
  funding rounds with investors, founders, and signals, each with its source.
  Each founder carries a photo, location, LinkedIn and X links, recent work
  history and education; each round investor carries its firm `slug` and
  svatlas.io page.
- **An investor:** `get_investor` with a firm's slug (from a round in
  `get_company`) or name returns its sourced fund facts, the rounds it is
  recorded in, and its partners with photo, title, LinkedIn and X. With a
  partner's name (and firm), LinkedIn URL or id it returns that person's
  background facts, each with its source URL, and the companies they
  personally backed. If the answer says `ambiguous`, ask which person or call
  again with one candidate's id.
- **Founders:** `search_people` with keywords, program, vertical, location,
  or founding-year window.
- **What changed:** `company_updates` returns sourced product announcements
  for companies on the person's lists.
- **Missing details:** `enrich_company` or `enrich_founder` queues a refresh.
  Say it was queued; the result appears later, not in this answer.
- **Not in Atlas:** `register_company` with the company's website adds it and
  returns its slug; its founders and investors fill in within minutes.
  `register_founder` with a LinkedIn URL (or a full name) adds a founder the
  company's own pages do not name.

Every fact in Atlas comes from a public page. Quote the source link when you
state a number or a date, and say plainly when Atlas has no data on
something instead of filling the gap. Link companies as
`https://svatlas.io/companies/<slug>`, firms as `https://svatlas.io/firms/<slug>`
and partners by the `url` each result carries.
