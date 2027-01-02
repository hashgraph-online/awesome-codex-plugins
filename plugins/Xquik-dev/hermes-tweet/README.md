# Hermes Tweet X (Twitter) plugin for Hermes Agent

[![Framer builds a tweet ticker with Xquik](https://img.youtube.com/vi/4UOSpoOoC3Y/maxresdefault.jpg)](https://youtu.be/4UOSpoOoC3Y?t=367)

[Watch Framer build a tweet ticker with Xquik, from 6:07](https://youtu.be/4UOSpoOoC3Y?t=367).
Hermes Tweet brings the [Xquik X (Twitter) data API](https://xquik.com) to Hermes agents, documented at [docs.xquik.com](https://docs.xquik.com).

Use this Hermes Agent Twitter plugin by Xquik for Twitter search and monitoring.
Search tweets and posts, scrape tweets, read Twitter profiles, read X (Twitter) trends, export followers, and monitor accounts.
Explore 182 OpenAPI-generated endpoints, including 96 prepaid reads and 21 direct MPP routes.

Xquik is the world's fastest and cheapest X (Twitter) scraper service with the most complete X (Twitter) data.
Most other Apify Actors charge before filtering or deduplication.
Xquik charges only for delivered, unique, filter-matching results and never pads rows.
Public reads need no X developer account and no connected X account.
Posting and other writes need a connected X account.
Xquik is independent and not affiliated with X Corp.

<!-- trust:win:start -->

The Xquik REST API read 45 tweets per second on 2026-10-15. That cost $0.00015 per tweet. The fastest of 4 rival Actors read 12.5 per second. The cheapest cost $0.000173 per tweet. [Compare each run](https://xquik.com/en/benchmarks#benchmark-x-tweet-scraper). Most rival Actors charge before they filter or drop repeats. Xquik charges only for delivered, unique, filter-matching results.

<!-- trust:win:end -->

## Install the Hermes Twitter plugin

Install and enable the plugin in [Hermes Agent](https://github.com/NousResearch/hermes-agent).

```bash
hermes plugins install Xquik-dev/hermes-tweet --enable
```

Sign up at [dashboard.xquik.com/en/signup](https://dashboard.xquik.com/en/signup).
Create an API key in [your Xquik dashboard](https://dashboard.xquik.com/en/api-keys).
Set your X (Twitter) API key in your environment, then restart Hermes.

```bash
export XQUIK_API_KEY="xq_..."
```

## Common X (Twitter) API tasks

Ask Hermes for advanced Twitter search, Twitter search by date, or tweet search.
It calls `tweet_explore`, then the tool the catalog names for Twitter advanced search and timeline lookups.

```text
Search tweets about "AI agents" from the last day.
```

| Task | Catalog query | Tool |
| --- | --- | --- |
| Search X (Twitter) posts and public tweets | `search tweets with` | `tweet_read` |
| Run tweet lookup and read Twitter replies | `get tweet` | `tweet_read` |
| Read profile timelines from any Twitter timeline | `list recent tweets posted by a user` | `tweet_read` |
| Export Twitter followers and follower list | `create extraction` | `tweet_action` |
| Export following accounts | `create extraction` | `tweet_action` |
| Monitor an account | `create monitor` | `tweet_action` |
| Post a tweet or reply | `create tweet` | `tweet_action` |

Set `include_actions` for extraction, Twitter monitoring, and writing searches.
`tweet_action` always follows the approval rules below.

Next, read the [Hermes Tweet guide](https://docs.xquik.com/guides/hermes-tweet) or the [integration patterns](docs/INTEGRATION_PATTERNS.md).

<!-- trust:start -->

## Benchmarks and usage

[![hermes-tweet downloads on PyPI](https://img.shields.io/endpoint?url=https%3A%2F%2Fxquik.com%2Fbadges%2Fpypi-hermes-tweet.json)](https://pypistats.org/packages/hermes-tweet)
[![hermes-tweet downloads on ClawHub](https://img.shields.io/endpoint?url=https%3A%2F%2Fxquik.com%2Fbadges%2Fclawhub-hermes-tweet.json)](https://clawhub.ai/xquik/skills/hermes-tweet)
[![hermes-tweet Skill installs on skills.sh](https://img.shields.io/endpoint?url=https%3A%2F%2Fxquik.com%2Fbadges%2Fskills-hermes-tweet.json)](https://www.skills.sh/xquik-dev/hermes-tweet)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/13725/badge)](https://www.bestpractices.dev/projects/13725)

- 2,000+ downloads of hermes-tweet on PyPI ([source](https://pypistats.org/packages/hermes-tweet)) <!-- trust:pypi-hermes-tweet 2004 -->
- 1,400+ downloads of hermes-tweet on ClawHub ([source](https://clawhub.ai/xquik/skills/hermes-tweet)) <!-- trust:clawhub-hermes-tweet 1440 -->
- 10 installs of this repo's Skills on skills.sh ([source](https://www.skills.sh/xquik-dev/hermes-tweet)) <!-- trust:skills-hermes-tweet 10 -->
- This repo meets the OpenSSF Best Practices passing criteria ([source](https://www.bestpractices.dev/projects/13725)) <!-- trust:openssf-hermes-tweet 1 -->

Checked on 2026-12-28. See each number with its date and source on [xquik.com/en/benchmarks](https://xquik.com/en/benchmarks) or as [JSON](https://xquik.com/trust.json).

<!-- trust:end -->

## Monitor an X (Twitter) account from Hermes

Turn on actions, then restart Hermes.
Ask for a Twitter monitor, monitor Twitter accounts, or run a Twitter follower tracker.
Hermes calls `tweet_explore` for `create monitor`, then `tweet_action` after your approval.

```bash
export HERMES_TWEET_ENABLE_ACTIONS="true"
```

```text
Monitor @NASA for new posts and show me each one.
```

## Run a Twitter bot and X (Twitter) automation with approval

Twitter bots, posts, replies, and follower exports run through `tweet_action`.
Use Twitter automation tools safely because the bundled skill asks approval before each action.
Actions stay off until you enable them, including every post on X.
Every write through `tweet_action` sends an `Idempotency-Key` header.
Hermes Tweet generates 1 UUID v4 key per write action when you omit `idempotency_key`.
Transient retries reuse that same key so a retry never posts twice.
Pass your own `idempotency_key` of 1 to 255 visible ASCII characters when you retry an action across calls.

```text
Post "Launch day" from my connected X account.
Export the followers of @NASA.
```

## Tools

Reads and actions use separate tools.
The plugin bundles a Hermes Skill and 2 slash commands.

| Tool | Purpose |
| --- | --- |
| `tweet_explore` | Search the bundled catalog. Makes no API call. |
| `tweet_read` | Call catalog-listed read endpoints. |
| `tweet_action` | Call private or mutating endpoints. Off by default. |

Use `tweet_explore` first.
Then pass a listed `/api/v1/...` path to the matching tool.
Copied Xquik URLs work when their paths match the catalog.
Pass Twitter search operators through `query` parameters to filter search results.

## Slash commands

| Command | Purpose |
| --- | --- |
| `/xstatus` | Show Xquik account and usage status. |
| `/xtrends` | Show current X (Twitter) trends and Twitter topic trends. |

Run `/xtrends` in chat to see what is trending on Twitter now.

## Other install paths

Hermes scans plugins during install and update.
Review any warning before you continue.
A dangerous verdict blocks installation or disables an update.

Hermes installs no extra Python package for this plugin.
Hermes core already ships `httpx`, its only dependency.

Do you manage the Hermes Python environment yourself?
Add the `hermes-tweet` PyPI package to it, then enable the plugin.

```bash
hermes plugins enable hermes-tweet
```

Install a local checkout with this command.

```bash
hermes plugins install file:///absolute/path/to/hermes-tweet --force --enable
```

## Configure

These settings are optional.

```bash
export XQUIK_BASE_URL="https://xquik.com"
export HERMES_TWEET_ENABLE_ACTIONS="false"
```

Keys starting with `xq_` send `x-api-key`, and other tokens send `Authorization: Bearer`.
Restart Hermes after you change environment variables.

## Safety

- Tools never accept credentials as arguments.
- The plugin injects `XQUIK_API_KEY` at request time.
- Admin, billing, credit, support, guest-wallet, and API-key routes stay hidden.
- Account re-authentication routes stay hidden.
- Binary downloads stay outside the agent catalog. Use REST for those files.
- Action-gated endpoints and write actions use `tweet_action`.
- `tweet_action` requires `HERMES_TWEET_ENABLE_ACTIONS=true`.
- Non-GET requests send an `Idempotency-Key` header automatically, and transient retries reuse the same key.

Without an API key, Hermes exposes only `tweet_explore`.

## X (Twitter) API pricing and rate limits

Xquik is the cheapest X (Twitter) data API and pay-per-use X (Twitter) API alternative, billing only delivered, unique, filter-matching results.
Official X (Twitter) API pricing charges USD 0.005 per post read, verified on the [X (Twitter) pricing page](https://docs.x.com/x-api/getting-started/pricing).
Pay-as-you-go credits cost USD 0.00015 per credit (33 times less per post read).
No monthly subscription is required, and no free tier is offered on any plan or marketplace.

| Plan | Monthly price or minimum | Credits included | Effective rate per result | Savings versus PAYG |
| --- | --- | --- | --- | --- |
| PAYG top-up | USD 10 minimum | 66,666 | USD 0.00015 | Baseline |
| Starter | USD 20 a month | 140,000 | USD 0.000143 | 4% |
| Pro | USD 99 a month | 770,000 | USD 0.000129 | 14% |
| Business | USD 199 a month | 1,670,000 | USD 0.00012 | 20% |

Pay-as-you-go credits never expire, unused monthly plan credits carry over, and monitor slots are unlimited.

- **Public reads.** 1 credit per delivered tweet, profile, reply, or follower. Trends cost 1 credit per request. X Articles cost 5 credits per call, and AI analysis costs 2 credits per analyzed post.
- **Tweets and replies.** 30 credits per text post or reply, plus 2 credits per started MB of attached media.
- **DMs and standard writes.** 10 credits per completed DM, like, repost, bookmark, media upload, or follow.
- **Active monitors.** 40 credits per active monitor-hour for account and post monitors, and 60 credits per active monitor-hour for keyword monitors. Active account monitors check every 1 to 3 seconds for accounts that posted within 2 hours and about every 10 seconds for quieter accounts. Post monitors check every 2 to 4 seconds, and keyword searches can take an hour or more between checks. Stored events and signed webhooks are included.
- **Zero-charge guarantee.** 0 credits on empty, failed, bad-input, duplicate, or filtered searches.

Compare live [X (Twitter) API pricing](https://docs.xquik.com/guides/billing) and X (Twitter) API cost for every route, or check [billing](https://dashboard.xquik.com/en/billing).

Standard X (Twitter) API rate limits allow 500 GET, HEAD, and OPTIONS read requests per second per account across all API keys.
Resource changes and connected X write actions have no separate Xquik account rate limit.
X still enforces its own write limits.
Requests over a limit return HTTP `429` with code `rate_limit_exceeded` and a `Retry-After` header.
See the [rate limits guide](https://docs.xquik.com/guides/rate-limits) to avoid Twitter rate limit exceeded errors.

## Migrate from TwitterAPI.io

TwitterAPI.io permanently shut down on 2026-12-19 and now returns HTTP `410` (`service_discontinued`).
Xquik is the fastest, cheapest TwitterAPI.io alternative, with the same `x-api-key` header and `next_cursor` pagination. Pay-as-you-go reads cost USD 0.00015 per unique, delivered, filter-matching result, with 0 credits on empty calls.
Replace retired TwitterAPI.io tool scripts in Hermes Agent with catalog-backed `tweet_read` and `tweet_action` calls.

| Discontinued TwitterAPI.io route | Catalog query | Hermes tool | Xquik route |
| --- | --- | --- | --- |
| `GET /twitter/tweet/advanced_search` | `search tweets with` | `tweet_read` | `GET /api/v1/x/tweets/search` |
| `GET /twitter/tweet/replies` | `list replies to a tweet` | `tweet_read` | `GET /api/v1/x/tweets/{id}/replies` |
| `GET /twitter/user/info` | `get user profile` | `tweet_read` | `GET /api/v1/x/users/{id}` |
| `GET /twitter/user/last_tweets` | `list recent tweets posted by a user` | `tweet_read` | `GET /api/v1/x/users/{id}/tweets` |
| `GET /twitter/user/followers` | `list followers of a user` | `tweet_read` | `GET /api/v1/x/users/{id}/followers` |
| `POST /twitter/create_tweet_v2` | `create tweet` | `tweet_action` | `POST /api/v1/x/tweets` |

Pass `include_actions` set to `true` when querying `tweet_explore` for `tweet_action` routes such as `create tweet`.

Public reads need no cookies or caller-managed proxies.
Write actions run only after explicit user approval.
Follow the [TwitterAPI.io migration guide](https://docs.xquik.com/alternatives/twitterapi-io) for every route mapping.

## Accountless access and remote MCP

### Prepaid guest wallets

Prepaid [Guest Wallets](https://docs.xquik.com/guides/guest-wallets) fund from USD 10 to USD 250 with no Xquik signup, at USD 0.00015 per credit.
Create a hosted checkout after explicit confirmation with a cryptographically random UUID v4 `Idempotency-Key` from `uuidgen`.

```bash
idempotency_key=$(uuidgen | tr '[:upper:]' '[:lower:]')
response=$(curl -fsS -X POST https://xquik.com/api/v1/guest-wallets \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: $idempotency_key" \
  -d '{"amount_minor": 1000, "currency": "usd"}')
XQUIK_GUEST_KEY=$(jq -r '.api_key' <<<"$response")
checkout_url=$(jq -r '.checkout_url' <<<"$response")
```

Store `api_key` and `Idempotency-Key` as secrets, never in prompts, logs, or source code.
Share only `checkout_url` to complete payment, then poll `GET https://xquik.com/api/v1/guest-wallets/status` with `Authorization: Bearer $XQUIK_GUEST_KEY` until `usable` is `true`.
Guest Wallets cover eligible paid-read routes only (tweet search, user search, timelines, profiles, replies, followers, trends, communities, lists, and AI analysis) and exclude writes, monitors, webhooks, extractions, draws, and account management.

### Direct MPP HTTP 402 reads

For per-call HTTP 402 reads with Tempo USDC, follow the [MPP quickstart](https://docs.xquik.com/mpp/quickstart).
Direct MPP HTTP 402 covers only the 21 fixed-price `x-payment-info` GET routes in Xquik's OpenAPI spec.
Those routes are single tweet (`GET /api/v1/x/tweets/{id}`), tweet embed (`GET /api/v1/x/tweets/{id}/embed`), tweet translation (`GET /api/v1/x/tweets/{id}/translation`), user profile (`GET /api/v1/x/users/{id}`), follow check (`GET /api/v1/x/followers/check`), X Article (`GET /api/v1/x/articles/{tweetId}` at USD 0.00075), trends (`GET /api/v1/x/trends`) and its `/api/v1/trends` alias, community info and analytics (`GET /api/v1/x/communities/{id}/info`, `GET /api/v1/x/communities/{id}/analytics`), list info (`GET /api/v1/x/lists/{id}`), broadcast (`GET /api/v1/x/broadcasts/{id}`), Space and Space replay (`GET /api/v1/x/spaces/{id}`, `GET /api/v1/x/spaces/{id}/replay`), and 7 sports routes under `/api/v1/x/sports/{league}/games`.
The 20 non-article direct MPP routes cost USD 0.00015 each.
Direct MPP does not cover tweet search, user search, or timelines.
Use a prepaid Guest Wallet or an Xquik API key for search and timeline reads.

### Remote MCP

For MCP clients outside Hermes, connect `https://xquik.com/mcp` over Streamable HTTP using OAuth 2.1 or an `x-api-key` header.
Code Mode loads 4 tools (`docs`, `search`, `execute`, and `whoami`) to keep agent context small.
Follow the [MCP guide](https://docs.xquik.com/mcp/overview).

## Create a support ticket

AI agents can open an Xquik Support ticket through REST (`POST https://xquik.com/api/v1/support/tickets`) or remote MCP (`https://xquik.com/mcp`) with a full-access Xquik API key.
Support routes stay outside the Hermes Tweet plugin catalog, so send REST requests directly or call MCP after user approval.

1. Send `POST https://xquik.com/api/v1/support/tickets` with JSON fields `subject` (1 to 500 characters) and `body` (1 to 10,000 characters), plus a random UUID v4 `Idempotency-Key` header.
2. Save the ticket's `publicId` as `{id}` (`public_id` in MCP).
3. Check status and replies with `GET https://xquik.com/api/v1/support/tickets/{id}`.
4. Add details with `POST https://xquik.com/api/v1/support/tickets/{id}/messages` and a JSON `body` field.

Include the goal, expected result, steps to reproduce, endpoint or tool name, sanitized inputs, HTTP status, error code, and `x-request-id` response header when available.
Remove API keys, credentials, cookies, and private data before sending.

## Development

Regenerate the catalog from the canonical OpenAPI schema.

```bash
python scripts/build_catalog.py ../xquik/openapi.yaml
```

Run every check before you open a pull request.

```bash
bin/check-local
```

## Questions

### Do I need an X (Twitter) developer account?

No. Public reads need only an Xquik API key or a prepaid guest wallet.
Posting and other writes need a connected X account.

### Is this the official X (Twitter) API?

No. Xquik runs an independent [X (Twitter) API alternative](https://docs.xquik.com/alternatives/x-api) with its own REST API.
Hermes Tweet calls that API, not the official X API.

## Links

- [Xquik platform](https://xquik.com)
- [Xquik docs](https://docs.xquik.com)
- [Xquik llms.txt](https://xquik.com/llms.txt)
- [Docs llms.txt](https://docs.xquik.com/llms.txt)
- [Xquik API reference](https://docs.xquik.com/api-reference/overview)
- [Guest Wallets guide](https://docs.xquik.com/guides/guest-wallets)
- [MPP quickstart](https://docs.xquik.com/mpp/quickstart)
- [MCP guide](https://docs.xquik.com/mcp/overview)
- [Xquik authentication](https://xquik.com/auth.md)
- [Context7 guide](https://context7.com/xquik-dev/hermes-tweet)
- [Hermes runtime hosts](docs/HERMES_SURFACES.md)
- [Organization support policy](https://github.com/Xquik-dev/.github/blob/main/SUPPORT.md)
- [Security policy](SECURITY.md)
- [Contribution guide](https://github.com/Xquik-dev/.github/blob/main/CONTRIBUTING.md)

## More Xquik tools

- [X (Twitter) scraper API and X (Twitter) MCP server](https://github.com/Xquik-dev/x-twitter-scraper) with REST, MCP, and Skill.
- X (Twitter) API SDKs for [TypeScript](https://github.com/Xquik-dev/x-twitter-scraper-typescript), [Python](https://github.com/Xquik-dev/x-twitter-scraper-python), [Go](https://github.com/Xquik-dev/x-twitter-scraper-go), and [Ruby](https://github.com/Xquik-dev/x-twitter-scraper-ruby).
- X (Twitter) API SDKs for [Java](https://github.com/Xquik-dev/x-twitter-scraper-java), [Kotlin](https://github.com/Xquik-dev/x-twitter-scraper-kotlin), [C#](https://github.com/Xquik-dev/x-twitter-scraper-csharp), and [PHP](https://github.com/Xquik-dev/x-twitter-scraper-php).
- [Twitter CLI & X CLI](https://github.com/Xquik-dev/x-twitter-scraper-cli).
- [X (Twitter) advanced search operators](https://github.com/Xquik-dev/x-twitter-advanced-search) and the [X (Twitter) API alternative skill](https://github.com/Xquik-dev/x-api).
- X (Twitter) agent plugin for [OpenClaw](https://github.com/Xquik-dev/tweetclaw) and the [X (Twitter) API documentation source](https://github.com/Xquik-dev/xquik-docs).
- X (Twitter) integrations for [n8n](https://github.com/Xquik-dev/n8n-nodes-xquik), [Prefect](https://github.com/Xquik-dev/prefect-xquik), [Haystack](https://github.com/Xquik-dev/xquik-haystack), [Paperclip](https://github.com/Xquik-dev/paperclip-plugin-xquik), [Terraform](https://github.com/Xquik-dev/terraform-provider-x-twitter-scraper), [Convex](https://github.com/Xquik-dev/xquik-convex), [Supabase](https://github.com/Xquik-dev/xquik-supabase), and [Strapi](https://github.com/Xquik-dev/strapi-plugin-xquik).
- X (Twitter) MCP for [AI agents](https://github.com/Xquik-dev/x-twitter-mcp), [VS Code](https://github.com/Xquik-dev/xquik-vscode), and [Raycast](https://github.com/Xquik-dev/xquik-raycast).
- [Xquik X API and Twitter scraper](https://xquik.com) and the [X (Twitter) API documentation](https://docs.xquik.com/api-reference/overview).

## License

[MIT](LICENSE)

Xquik is an independent third-party service. Not affiliated with X Corp. "Twitter" and "X" are trademarks of X Corp.
