# GrowthRouter for Codex

GrowthRouter finds people who asked for what you built in the last 14 days on Reddit, X, Hacker News, YouTube, forums and Google, each with the link, a checked quote and a fit score, and drafts a helpful reply in your voice. It also plans where to post and shows which reply brought a signup.

**It never posts or sends anything.** You read every draft and send it yourself.

This repo is a Codex plugin marketplace with one plugin: `growthrouter`. The plugin connects Codex to GrowthRouter's hosted MCP server (`https://app.growthrouter.dev/mcp`) and adds a skill that tells Codex how to use it.

## Install

1. Create a free account at https://app.growthrouter.dev and make an API key at https://app.growthrouter.dev/#/keys (it starts with `gr_` and is shown once).
2. Put the key in your shell profile, then open a new terminal:

   ```bash
   export GROWTHROUTER_API_KEY=gr_your_key
   ```

3. Add the marketplace and install the plugin:

   ```bash
   codex plugin marketplace add thoufeekx/growthrouter-codex
   codex plugin add growthrouter@growthrouter
   ```

In the Codex app: Settings → Plugins → menu next to search → Add more… → `https://github.com/thoufeekx/growthrouter-codex.git`, then install GrowthRouter.

**Without the plugin** (MCP server only, no skill):

```bash
codex mcp add growthrouter --url https://app.growthrouter.dev/mcp --bearer-token-env-var GROWTHROUTER_API_KEY
```

## First prompts

- `Use GrowthRouter to find people asking for my product: https://your-product.com`
- `Use GrowthRouter to draft replies for my best 5 leads.`
- `Use GrowthRouter to plan where to post my product this week with a $0 budget.`
- `Use GrowthRouter to show me which post brought signups this week.`

## Tools

`add_product`, `find_leads`, `draft_outreach`, `research_audience`, `plan_budget`, `write_drafts`, `preflight_post`, `get_receipts`, `which_post_worked`, `list_sites`, `create_tracked_link`, `send_feedback`.

## Permissions and data

- **Authentication:** an API key you create, read from the `GROWTHROUTER_API_KEY` environment variable and sent as `Authorization: Bearer`. It is never stored in this repo. Codex asks before each tool call unless you allow it.
- **What is sent:** your product URL and the requests your agent makes.
- **What it never does:** post, reply, DM or email anyone. Drafts only.
- **Cost:** pay only for what you use. Maybes, drafts and searches that find nobody are free. Results depend on who is asking right now, so no number of leads is promised. Pricing: https://growthrouter.dev/pricing
- **Failures:** HTTP 401 means the key is missing or wrong (make one at https://app.growthrouter.dev/#/keys). `no_credits` (402) means you are out of credits.

Privacy: https://growthrouter.dev/privacy · Terms: https://growthrouter.dev/terms · Docs: https://growthrouter.dev/docs/

Also listed in the official MCP Registry as `io.github.thoufeekx/growthrouter`.

## License

MIT for the files in this repo. The GrowthRouter service has its own terms.
