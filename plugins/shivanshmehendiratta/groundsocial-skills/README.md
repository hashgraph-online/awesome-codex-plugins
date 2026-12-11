# Groundsocial research skills

Social media research workflows for AI agents: viral outliers, Reddit pain points, competitor ad teardowns,
influencer shortlists, app review insights, trend radar, launch buzz, lead signals and more. They work in Claude
Code, Codex, Cursor, Gemini CLI, GitHub Copilot and any agent that reads the [Agent Skills](https://agentskills.io)
format.

```bash
npx skills add shivanshmehendiratta/groundsocial-skills
```

Each skill is a workflow, not an endpoint list: which calls to make and in what order, what to look for, and what
the final brief should contain. Every skill ships with a worked example run against the live API, its expected
cost in credits, and a table of the exact endpoints and MCP tools it uses.

The data comes from [Groundsocial](https://groundsocial.dev): one REST API and hosted MCP server for public data
from 82 platforms, including Reddit, X, TikTok, Instagram, YouTube, Threads, Bluesky, Telegram, LinkedIn, Hacker
News, GitHub, the Meta, Google and LinkedIn ad libraries, the App Store, Google Play, Google Search and Trends,
Amazon, Spotify and Apple Music. **New accounts get [100 free credits](https://groundsocial.dev/app/sign-in?new=1),
no card.**

## Skills

| Skill | Ask your agent | Platforms | Typical cost |
|---|---|---|---|
| [viral-outlier-finder](skills/viral-outlier-finder/SKILL.md) | "Which of @duolingo's TikToks beat their normal views, and why?" | TikTok, YouTube, Instagram, X, Threads, Bluesky | 2-50 credits |
| [reddit-pain-point-miner](skills/reddit-pain-point-miner/SKILL.md) | "What do small businesses hate about invoicing software?" | Reddit, Hacker News | 10-30 |
| [competitor-ad-teardown](skills/competitor-ad-teardown/SKILL.md) | "What ads is Notion running on Meta, Google and LinkedIn?" | Meta, Google, LinkedIn ad libraries | 9-40 |
| [influencer-shortlist](skills/influencer-shortlist/SKILL.md) | "Find 20 sourdough creators between 10k and 500k followers" | TikTok, YouTube, Instagram, X, Threads, Bluesky | 10-100 |
| [app-review-insights](skills/app-review-insights/SKILL.md) | "What are people complaining about in Duolingo's reviews?" | App Store, Google Play | 4-20 |
| [trend-radar](skills/trend-radar/SKILL.md) | "What's trending in the US today, and is it still rising?" | Google Trends, TikTok, YouTube, Bluesky, X | 8-20 |
| [launch-buzz-tracker](skills/launch-buzz-tracker/SKILL.md) | "How did the Ladybird alpha launch land on HN and Reddit?" | Hacker News, Reddit, Bluesky, GitHub | 8-30 |
| [lead-signals](skills/lead-signals/SKILL.md) | "Find people asking for a Brandwatch alternative this month" | Reddit, Bluesky, Threads, Hacker News, X | 3-25 |
| [hashtag-research](skills/hashtag-research/SKILL.md) | "Is #booktok worth using, and what niche tags go with it?" | TikTok, Instagram, YouTube | 3-15 |
| [cross-platform-digest](skills/cross-platform-digest/SKILL.md) | "Catch me up on Claude Code skills across every platform this week" | 8+ platforms in one call | 7-30 |
| [music-trend-tracker](skills/music-trend-tracker/SKILL.md) | "Which chart songs are big on TikTok, and how many videos use them?" | Apple Music, TikTok, Instagram, Spotify, SoundCloud | 4-30 |
| [telegram-channel-monitor](skills/telegram-channel-monitor/SKILL.md) | "How active is this Telegram channel, and which posts got the most views?" | Telegram | 2-20 |
| [brand-mention-scan](skills/brand-mention-scan/SKILL.md) | "What are people saying about Supabase this week?" | Reddit, HN, X, Bluesky, YouTube, Threads | 5-40 |
| [competitor-social-audit](skills/competitor-social-audit/SKILL.md) | "Audit Linear's socials and tell me what content works for them" | All major social platforms | 20-60 |
| [creator-vetting](skills/creator-vetting/SKILL.md) | "Is @creator's engagement real? Should we sponsor them?" | TikTok, Instagram, YouTube, X, Threads, Bluesky | 15-70 |
| [subreddit-research](skills/subreddit-research/SKILL.md) | "Which subreddits should I post my self-hosted tool in, and what are their rules?" | Reddit | 3-25 |
| [tiktok-trend-scan](skills/tiktok-trend-scan/SKILL.md) | "What's trending on TikTok in the US this week for fitness creators?" | TikTok | 2-20 |
| [youtube-transcript-research](skills/youtube-transcript-research/SKILL.md) | "Summarize what YouTubers say about the new Pixel, with timestamps" | YouTube | 3-40 |
| [comment-mining](skills/comment-mining/SKILL.md) | "Pull the objections and questions from the comments on this video" | YouTube, TikTok, Instagram, Reddit, X and more | 1-20 |
| [groundsocial-api](skills/groundsocial-api/SKILL.md) | Anything else: auth, finding endpoints, pagination, errors | All 82 | - |

One credit is one standard read. Credit packs start at $10 for 10,000 credits and never expire. Failed calls are
not charged. The worked examples in the skills together cost about 90 credits.

## Install

### Any agent (skills CLI)

```bash
npx skills add shivanshmehendiratta/groundsocial-skills                          # all skills
npx skills add shivanshmehendiratta/groundsocial-skills --skill lead-signals     # one skill
```

The [skills CLI](https://github.com/vercel-labs/skills) detects your agents (Claude Code, Codex, Cursor, Gemini
CLI, GitHub Copilot, Windsurf and others) and copies the skills into each one's skills folder.

### Claude Code plugin

Installs the skills and connects the Groundsocial MCP server:

```text
/plugin marketplace add shivanshmehendiratta/groundsocial-skills
/plugin install groundsocial-skills@groundsocial-skills
```

### Codex

`npx skills add shivanshmehendiratta/groundsocial-skills -a codex`, or copy `skills/*` into `~/.codex/skills/`.
The repo also ships a Codex plugin manifest (`.codex-plugin/plugin.json`). To connect the MCP server, add to
`~/.codex/config.toml`:

```toml
[mcp_servers.groundsocial]
url = "https://api.groundsocial.dev/mcp"
bearer_token_env_var = "GROUNDSOCIAL_API_KEY"
```

### Cursor

`npx skills add shivanshmehendiratta/groundsocial-skills -a cursor`, or copy `skills/*` into `.cursor/skills/`
in your project. For the MCP server, add to `.cursor/mcp.json`:

```json
{ "mcpServers": { "groundsocial": { "url": "https://api.groundsocial.dev/mcp",
  "headers": { "Authorization": "Bearer ${env:GROUNDSOCIAL_API_KEY}" } } } }
```

### Gemini CLI

As an extension (adds the MCP server and loads `AGENTS.md`, which points Gemini at the skills):

```bash
gemini extensions install https://github.com/shivanshmehendiratta/groundsocial-skills
```

Or `npx skills add shivanshmehendiratta/groundsocial-skills -a gemini-cli`.

### By hand

Copy any folder under `skills/` into your agent's skills directory (`~/.claude/skills/`, `~/.codex/skills/`,
`.cursor/skills/`, `~/.gemini/skills/`). Each one is a single `SKILL.md`.

## Set up access

Either:

- **REST:** get a key at [groundsocial.dev](https://groundsocial.dev/app/sign-in?new=1) (100 free credits) and
  `export GROUNDSOCIAL_API_KEY=gs_live_...` in your shell (never commit it). An agent can also create the account
  for you, but only after asking; see [groundsocial-api](skills/groundsocial-api/SKILL.md).
- **MCP:** connect `https://api.groundsocial.dev/mcp` (OAuth, or the API key as a Bearer token). The skills use the
  MCP tools when they're available; each skill lists the tool name for every call.

## Check it works

```bash
python3 scripts/validate.py                              # every endpoint each skill uses exists in the live catalogue (free, no key)
GROUNDSOCIAL_API_KEY=gs_live_... ./scripts/smoke.sh      # one cheap live call per skill, about 60 credits; needs curl and jq
```

## Why these skills

- **Baselines, not vanity numbers.** Outliers are judged against the account's own median, creators on
  engagement per follower and comment quality, trends on direction as well as size.
- **Cited output.** Every brief keeps links and verbatim quotes, so you can check the agent's claims.
- **More surfaces.** Ad libraries, app stores, Telegram, Hacker News, Google Trends and music charts sit next to
  the usual social platforms, so one skill can cross-check a signal on several of them.
- **Costs up front.** Each skill says what a run costs before you start; agents are told to ask before anything
  over about 200 credits.

## Notes

- Read-only. Nothing here posts, votes, follows or messages.
- Public, logged-out data only. Respect each platform's terms and people's privacy when you use the results.
- Issues and pull requests welcome, especially new research workflows. Run `python3 scripts/validate.py` before
  opening one.

## License

MIT
