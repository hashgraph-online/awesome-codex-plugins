---
name: linkedin-analytics
description: Analyze LinkedIn performance and manage engagement through Publora. Use when the user asks how a LinkedIn post or account performed (impressions, reach, reactions, comments, reshares, follower growth) or wants to react, comment, reshare or resolve an @mention. Not for creating posts (use linkedin-post).
---

# LinkedIn Analytics

<!-- claude-package:omit -->
Track impressions, engagement and follower growth for your LinkedIn posts and profile, and interact with posts through reactions, comments and reshares. Statistics come from the REST API; reactions, comments, reshares and mention lookups are MCP tools.
<!-- /claude-package:omit -->
<!-- claude-package:only (Claude plugin package only; ignore this block elsewhere)
React to, comment on and reshare LinkedIn posts, and resolve @mentions, with the
Publora MCP tools. LinkedIn statistics (impressions, reach, follower growth) are
not available through this plugin: on plans that include analytics they are
shown in the [Publora Dashboard](https://app.publora.com/dashboard).
-->

## Prerequisites

**Plans:** Reactions, comments and reshares work on the free Starter plan. The @mention directory (`linkedin_list_mentionables`) needs a paid plan. Profile-link lookup (`linkedin_person_lookup`) needs a paid plan or trial and a LinkedIn Page connected to Publora, and LinkedIn statistics need a plan that includes analytics. Current limits and pricing: [publora.com/pricing](https://publora.com/pricing).

### Getting Started

1. **Create account** at [publora.com/register](https://publora.com/register) (free)
2. **Connect LinkedIn** via OAuth in [Publora Dashboard](https://app.publora.com/dashboard)
   <!-- claude-package:omit -->
3. **Connect your agent** to the MCP server at `https://mcp.publora.com/mcp`:
   - **Upgrading a manual connection without `/mcp`:** Claude treats `https://mcp.publora.com` as a different server from the bundled one. Change that existing connection to `https://mcp.publora.com/mcp` in its current scope, preserving its authentication and chosen account; sign in again if requested. Alternatively, verify the bundled connection uses the intended account, then remove only the old manual entry. Do not add a second entry or delete credentials automatically.
   - **Publora tools already available** (the `publora-skills` plugin or the Publora connector in Claude): nothing to set up. Claude asks you to sign in to Publora the first time a tool runs.
   - **Agents that support OAuth** (Claude Code, Cursor, and the Claude and ChatGPT apps): add the server by URL and sign in, no API key needed. In Claude Code, add it and then run `/mcp` to sign in:

```bash
claude mcp add --transport http --scope user publora https://mcp.publora.com/mcp
```

   - **Agents without OAuth:** get an API key at [app.publora.com/dashboard/api](https://app.publora.com/dashboard/api) and send it as `Authorization: Bearer sk_YOUR_API_KEY`:

```bash
claude mcp add --transport http --scope user publora https://mcp.publora.com/mcp \
  --header "Authorization: Bearer sk_YOUR_API_KEY"
```

   Claude Desktop, Cursor, Codex, OpenClaw and the claude.ai connector each need a different config file or flow: see [client setup](https://docs.publora.com/mcp/client-setup) for the exact path and snippet.
<!-- /claude-package:omit -->
<!-- claude-package:only (Claude package only; ignore elsewhere)
3. **Sign in to Publora** when Claude asks, the first time a Publora tool runs.
   The plugin brings its own connection, so there is nothing to set up. If
   Publora ends up connected twice, keep only one connection; do not remove a
   connection, delete credentials or disconnect social accounts automatically.
-->

<!-- claude-package:omit -->
### REST API Fallback

If the MCP server is unavailable or returns errors, use the REST API directly:

**Base URL:** `https://api.publora.com/api/v1`

**Authentication:** Use `x-publora-key` header (NOT `Authorization: Bearer`):

```bash
# Get your connected platforms
curl -X GET "https://api.publora.com/api/v1/platform-connections" \
  -H "x-publora-key: sk_your_api_key"

# Get post statistics
curl -X POST "https://api.publora.com/api/v1/linkedin-post-statistics" \
  -H "x-publora-key: sk_your_api_key" \
  -H "Content-Type: application/json" \
  -d '{
    "platformId": "linkedin-abc123",
    "postedId": "urn:li:share:7123456789012345678",
    "queryTypes": "ALL"
  }'

# Get account statistics
curl -X POST "https://api.publora.com/api/v1/linkedin-account-statistics" \
  -H "x-publora-key: sk_your_api_key" \
  -H "Content-Type: application/json" \
  -d '{
    "platformId": "linkedin-abc123",
    "queryTypes": "ALL"
  }'
```
<!-- /claude-package:omit -->

**Platform ID Format:** `linkedin-{id}` where `{id}` comes from `list_connections`.

Example IDs: `linkedin-Tz9W5i6ZYG`, `linkedin-abc123xyz`

📖 **Full API documentation:** [docs.publora.com](https://docs.publora.com)

<!-- claude-package:omit -->
## Analytics Tools (REST only)

LinkedIn analytics are **not exposed as MCP tools**. The MCP server carries posting, media and LinkedIn engagement tools; statistics live only on the REST API, so call these endpoints directly with the `x-publora-key` header. Asking an agent for an `linkedin_post_stats` MCP tool will fail: there is no such tool.

### POST /linkedin-post-statistics
Engagement metrics for one post.

**Body:**
- `platformId`: platform connection ID (e.g. `linkedin-abc123`), from `list_connections`
- `postedId`: post URN (`urn:li:share:...` or `urn:li:ugcPost:...`)
- `queryTypes` (optional): `IMPRESSION`, `MEMBERS_REACHED`, `RESHARE`, `REACTION`, `COMMENT`, or `ALL`

**Returns:** impressions, unique impressions (members reached), reactions, comments, reshares, and a `cached` flag telling you whether the numbers came from cache.

### POST /linkedin-account-statistics
Aggregated statistics for the account.

**Body:** `platformId`, optional `queryTypes`, optional `aggregation` (`DAILY` or `TOTAL`, default `TOTAL`).

### POST /linkedin-followers
Follower count or growth over time.

**Body:** `platformId`, optional `period` (`lifetime` or `daily`), optional `dateRange` (`{start: {year, month, day}, end: {year, month, day}}`).

### POST /linkedin-profile-summary
Combined profile overview: followers plus statistics.

**Body:** `platformId`, optional `dateRange`.

```bash
curl -X POST "https://api.publora.com/api/v1/linkedin-post-statistics" \
  -H "x-publora-key: sk_your_api_key" \
  -H "Content-Type: application/json" \
  -d '{"platformId": "linkedin-abc123", "postedId": "urn:li:share:7123456789012345678", "queryTypes": "ALL"}'
```
<!-- /claude-package:omit -->
<!-- claude-package:only (Claude plugin package only; ignore this block elsewhere)
## Statistics

LinkedIn statistics are not exposed as MCP tools, so this plugin cannot fetch
them. When the user asks how a LinkedIn post or account performed, say so and
point them to the [Publora Dashboard](https://app.publora.com/dashboard), which
shows them on plans that include analytics. Do not ask the user for an API key.
-->

## Engagement Tools

### linkedin_create_reaction
React to a LinkedIn post.

**Parameters:**
- `postedId`: LinkedIn post URN (`urn:li:activity:`, `urn:li:share:` or `urn:li:ugcPost:`)
- `platformId`: Platform connection ID
- `reactionType`: One of the following:

| Type | Description |
|------|-------------|
| `LIKE` | Standard thumbs up |
| `PRAISE` | Clapping hands / applause |
| `EMPATHY` | Heart / love |
| `INTEREST` | Lightbulb / insightful |
| `APPRECIATION` | Supportive |
| `ENTERTAINMENT` | Funny / laughing |

### linkedin_delete_reaction
Remove your reaction from a post.

**Parameters:**
- `postedId`: LinkedIn post URN (`urn:li:activity:`, `urn:li:share:` or `urn:li:ugcPost:`)
- `platformId`: Platform connection ID

### linkedin_create_comment
Post a comment on a LinkedIn post (max 1,250 characters).

**Parameters:**
- `postedId`: LinkedIn post URN (`urn:li:activity:`, `urn:li:share:` or `urn:li:ugcPost:`)
- `platformId`: Platform connection ID
- `message`: Comment text (max 1,250 characters)
- `parentComment` (optional): Comment URN for nested replies

### linkedin_delete_comment
Remove a comment you made.

**Parameters:**
- `postedId`: LinkedIn post URN (`urn:li:activity:`, `urn:li:share:` or `urn:li:ugcPost:`)
- `commentId`: Comment URN or numeric ID
- `platformId`: Platform connection ID

### linkedin_create_reshare
Reshare an existing post, with optional commentary.

**Parameters:**
- `platformId`: platform connection ID
- `parent`: the post to reshare, as a **share URN** (`urn:li:share:...` or `urn:li:ugcPost:...`). Note the name: this tool takes `parent`, not `postedId` like the reaction and comment tools.
- `commentary` (optional): your text above the reshare, up to 3,000 characters
- `visibility` (optional): `PUBLIC` or `CONNECTIONS`, default `PUBLIC`. `CONNECTIONS` is for personal accounts.

Note: a LinkedIn feed URL carries an `activity` id, which is not always the same as the share id. Use the `postedId` returned by `get_post`, not a hand-converted activity id.

### linkedin_list_mentionables
Resolve names to the URNs that @mentions need, so you never hand-write a member id.

**Parameters:**
- `platformId` (optional): the LinkedIn connection the post will come from, from `list_connections`, so the person ids work for that connection
- `q` (optional): the name to search for
- `limit` (optional): how many results to return, 1-100, default 25

On the free Starter plan this tool returns `403 UPGRADE_REQUIRED`.

### linkedin_person_lookup
Turn a public profile link (`linkedin.com/in/<name>`) into a ready mention token, for people who never engaged with your Page. The lookup runs through the user's own connected LinkedIn Page.

**Parameters:**
- `platformId` (required): the LinkedIn Page's connection, or the personal profile of the member who connected that Page, from `list_connections`
- `profileUrl` (required): the public profile link. Links with an internal id (`/in/ACoA…`) are refused.

Paste `person.mention` into LinkedIn post text exactly as returned, not into comments. A `null` mention means the person cannot be mentioned: never build a token yourself. Each LinkedIn account has a daily allowance, shown in `allowance`. A profile LinkedIn did not find still spends one, so do not repeat a lookup that failed. On `PAID_PLAN_REQUIRED`, `NO_PAGE_AVAILABLE`, `NOT_PAGE_ADMIN` or a reconnect code, show the message to the user and wait. On `LINKEDIN_RATE_LIMITED`, wait for `retryAfter` seconds.

## Example Prompts

<!-- claude-package:omit -->
### Weekly Performance Review
```
Analyze my LinkedIn performance for the last 7 days.
Show me:
1. Which posts performed best
2. My engagement rate trends
3. Follower growth
4. Recommendations for improvement
```

### Post Analysis
```
Get detailed stats for my last 5 LinkedIn posts and identify patterns in what content resonates with my audience.
```
<!-- /claude-package:omit -->

### Engagement Campaign
```
React with PRAISE to my colleague's post about their promotion (urn:li:share:123456) and add a congratulatory comment.
```

<!-- claude-package:omit -->
### Follower Tracking
```
Show my LinkedIn follower growth for the last 30 days. How many new followers did I gain each week?
```
<!-- /claude-package:omit -->

<!-- claude-package:omit -->
## Metrics Reference

| Metric | Description |
|--------|-------------|
| `IMPRESSION` | Total times content appeared in feeds |
| `MEMBERS_REACHED` | Unique LinkedIn members who saw the post |
| `RESHARE` | Number of reposts/shares |
| `REACTION` | Total reactions (all types combined) |
| `COMMENT` | Number of comments |

## Engagement Rate Benchmarks

**Average LinkedIn engagement rates by follower count:**

| Followers | Good Engagement Rate |
|-----------|---------------------|
| < 5K | 3-5% |
| 5K-50K | 2-3% |
| 50K+ | 1-2% |

**Good performing posts typically have:**
- 2x your average impressions
- Comment-to-reaction ratio above 10%
- Engagement rate above your baseline
<!-- /claude-package:omit -->

## Important Notes

1. **URN formats**: Reactions and comments accept `urn:li:activity:<id>`, `urn:li:share:<id>` or `urn:li:ugcPost:<id>`. From a post URL, keep its activity id as `urn:li:activity:<id>`; never swap the prefix by hand. A reshare `parent` needs a share or ugcPost URN: use the `postedId` from `get_post`.

2. **Daily limits**: Publora gives comments and reactions separate daily budgets that reset at 00:00 UTC. Every sent attempt counts, failed ones too. On `429 LINKEDIN_DAILY_LIMIT_REACHED`, stop and wait until the returned `retryAt`; do not retry in a loop.

   <!-- claude-package:omit -->

3. **Analytics delay**: LinkedIn analytics may take up to 24 hours to fully populate. Querying immediately after posting returns partial data.

4. **Caching**: Analytics responses may be cached. The response includes a `cached` field indicating if data came from cache.

   <!-- /claude-package:omit -->

## Troubleshooting

| Error | Cause | Solution |
|-------|-------|----------|
| "Platform ID not found" | Invalid connection ID | Call `list_connections` to get valid IDs |
| "Post not found" | Wrong or hand-converted URN | Use the `postedId` from `get_post`, or the activity URN from the post URL unchanged |
| 429 `LINKEDIN_DAILY_LIMIT_REACHED` | Daily comment or reaction budget used up | Wait until `retryAt`; retrying sooner spends more of the budget |
| "message cannot exceed 1250 characters" | Comment too long | Shorten comment to under 1,250 chars |
