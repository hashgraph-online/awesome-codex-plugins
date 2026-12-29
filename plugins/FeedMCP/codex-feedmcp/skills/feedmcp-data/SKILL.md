---
name: feedmcp-data
description: Query public social media, creator marketing, ad library, and search trend data across 21 global and Chinese platforms (190+ endpoints: Xiaohongshu, Douyin, WeChat Official Accounts/Channels/Search, Weibo, Bilibili, Zhihu, Kuaishou, TikTok, YouTube, X, Instagram, Reddit, LinkedIn, Meta/Google Ads) via the FeedMCP MCP server. Always check endpoint price with free `find`/`describe` first and show max spend before calling `call`.
---

# FeedMCP Social & Market Data Skill (Codex)

Use the `feedmcp` MCP server (`https://api.feedmcp.com/mcp`) whenever the user asks for public posts, comments, creator profiles, creator rates, trending lists, ad library creatives, search index trends, or video transcripts across Chinese and global social platforms.

## Standard Workflow (Always Follow)

1. **Discover for free (`find`)**: Call `find` with a concise query (e.g., `"xiaohongshu notes search"`, `"wechat official account articles"`, `"douyin xingtu rates"`) to locate exact endpoint IDs and per-call USD prices. `find` is free and requires no authentication.
2. **Inspect schema for free (`describe`)**: Call `describe` with the chosen endpoint ID to verify required query parameters (`id`, `url`, `keyword`, `cursor`, etc.) and exact price.
3. **Budget guardrail before spending**:
   - Before multi-page or batch calls, state the exact endpoint ID, per-call price, page count, and maximum total spend to the user.
   - Always pass `max_price` when invoking `call` if the user gave a budget cap, and pass `idempotency_key` for retriable jobs.
   - Failed upstream calls are not charged.
4. **Fetch normalized JSON (`call`)**: Invoke `call` with `endpoint` and `params`. Parse the uniform response envelope (`data`, `next_cursor`, `cost_usd`).
5. **Check balance (`account`)**: Call `account` (free, requires auth) when the user asks for remaining credit or if a paid call reports insufficient balance.

## Platform Quick Reference

- **Xiaohongshu (RedNote + PGY)**: `xiaohongshu.notes.search`, `xiaohongshu.notes.get`, `xiaohongshu.notes.comments.list`, `xiaohongshu.users.get`, `xiaohongshu.pgy.creators.search`, `xiaohongshu.pgy.keywords.metrics`
- **Douyin (+ Xingtu & Ocean Engine Index)**: `douyin.videos.search`, `douyin.videos.comments.list`, `douyin.trends.list`, `douyin.xingtu.creators.rates.get`, `douyin.index.keywords.history`
- **WeChat**: `wechat_mp.accounts.articles.list`, `wechat_mp.articles.get`, `wechat_mp.articles.stats`, `wechat_channels.videos.search`, `wechat.index.history`
- **Other Chinese**: `weibo.*`, `bilibili.*`, `zhihu.*`, `kuaishou.*`
- **Global**: `tiktok.*`, `youtube.*` (including `youtube.videos.transcript.get`), `x.*`, `instagram.*`, `reddit.*`, `linkedin.*`, `meta.ads.*`, `google.ads.*`

## Authentication

- Codex connects to `https://api.feedmcp.com/mcp` via OAuth 2.1 (dynamic client registration) or a Bearer `FEEDMCP_API_KEY`.
- New accounts get `$0.10` free trial credit (no card required) at `https://feedmcp.com/console/keys/?utm_source=codex_plugin`.
