---
name: posttab
description: Local-first, browser-native AI social media growth OS (MCP + CLI + Multi-Browser Extension for Chrome, Arc, Brave, Edge, Vivaldi & Dia) across X (Twitter), LinkedIn, Substack, Reddit, Medium, Threads, Bluesky, YouTube Shorts, TikTok, Instagram, and Facebook — zero social media API keys required. Use whenever the user asks to publish, draft, schedule, cross-post, write threads, repurpose articles/changelogs/git diffs for social media, attach first-comment links/auto-plugs, check post preflight rules, read engagement metrics, import historical posts, manage Brand Voice, read/reply to comments, quote posts, clip swipe-file inspiration, or search Reddit/X/LinkedIn/Substack for high-intent discussions.
---

# PostTab — Local-First AI Social Growth Skill

PostTab drives your real, logged-in browser tabs (Google Chrome, Arc, Brave, Microsoft Edge, Vivaldi, or Dia) via a local loopback bridge (`ws://127.0.0.1:19428`) and stores everything in a local SQLite ledger (`~/.posttab/posttab.db`). Cookies, drafts, comments, swipe clips, and analytics never leave the user's machine.

## Prerequisites

- **MCP server** configured: `claude mcp add posttab -- npx -y posttab-mcp` (requires Node.js 22.13+).
- **PostTab browser extension** installed 1-click from the [Chrome Web Store](https://chromewebstore.google.com/detail/ojocbpdkpjdgldocigehjodijopkifba) (or standalone ZIP from `https://posttab.app/download` for Chrome 116+, Arc, Brave, Edge, Vivaldi, and Dia) and signed in to target platforms in the same profile.
- **CLI fallback** (offline/scriptable): `npx posttab <preflight|schedule|publish|ledger|export|voice|ideas>`.

## Non-Negotiable Operating Rules

1. **Always check setup, plan & voice first**:
   - Before drafting or publishing, call `list_platforms` (verify `extensionConnected: true`, active `plan`, `features`, and `signedInPlatforms`).
   - If `features.contentManagement` is `true` (Pro/Lifetime), call `manage_brand_voice({ action: "get" })` (or read `posttab://voice-profile`) so every draft sounds like the user. On Free plans, skip `manage_brand_voice` and match the user's tone from the current repo, reference text, or product intro.
2. **Direct publish for posts, draft-first for replies/comments/quotes**:
   - `publish_post`, `publish_article`, and `publish_video` default to `mode: "auto_publish"` (or that browser profile's Extension Settings preference): PostTab fills the composer and clicks Post/Schedule automatically, falling back to `draft_ready` if confirmation is blocked. Pass `mode: "draft"` whenever the user asks to preview first.
   - `draft_first_comment`, `draft_reply`, and `quote_post` default to `mode: "draft"` (human preview); pass `mode: "auto_publish"` only when the user asks to send immediately.
   - If any call returns `status: "draft_ready"`, tell the user to review the opened tab and click Send. If any delivery returns `pending_confirmation`, check `list_posts` or the platform before retrying — never double-post.
3. **Never blast identical copy across clashing platforms**:
   - Pass `variants` in a **single** `publish_post` or `manage_schedule` call so each platform gets native copy (punchy thread on X, `<210`-char hook before LinkedIn's `...more` fold, conversational non-promotional breakdown with explicit `subreddit` + `title` + optional `flair` on Reddit, `<=300` chars on Bluesky, `<=500` chars on Threads).
4. **Move outbound links into `firstComment`**:
   - On X and LinkedIn, outbound links in the main body reduce reach. Put product/article URLs in `firstComment` so PostTab attaches the follow-up auto-plug right after publishing.
5. **Run `check_post_preflight` before opening tabs**:
   - Catch character-limit overflows, flattened threads, missing subreddits, LinkedIn fold truncation, and cross-post spam risks offline before touching the browser.
6. **Respect anti-ban rate limits**:
   - Never loop or force rapid retries on `get_post_metrics(refresh: true)` (15m cooldown), `import_history` (10m cooldown), `get_post_comments(refresh: true)` (5m cooldown), or `search_posts` (5m cooldown, max 20 results). If a login/challenge wall is reported, pause and ask the user to sign in.

## Core Workflows

### 1. Ship & Launch from Git Diff / Changelog
1. Inspect recent commits or changelog notes.
2. Call `list_platforms` + `manage_brand_voice({ action: "get" })`.
3. Build ONE multi-platform batch with `variants`:
   - `x`: 3–6 segment `thread` + `firstComment` with release URL.
   - `linkedin`: short `<200`-char hook, blank line, concrete takeaway, optional `documentPdf` carousel, URL in `firstComment`.
   - `reddit`: honest builder post with `subreddit`, concise `title` (`<=300` chars), optional `flair`, zero marketing hype.
   - `bluesky` / `threads`: tight native summary or short `thread`.
4. Call `check_post_preflight` and resolve warnings.
5. Call `publish_post` (or `manage_schedule({ action: "upsert", ... })` to plan a multi-day launch week without opening tabs yet).

### 2. Repurpose 1 Long-Form Article into a 5-Day Campaign
1. Read a local Markdown file or call `extract_article({ url })` (Pro).
2. Publish long-form destinations via `publish_article` (`x` Articles, `substack`, `medium`, `linkedin`) with `canonicalUrl` preserved.
3. Plan 4–5 staggered derivative posts over the next week with `manage_schedule({ action: "upsert" })` (X thread, LinkedIn takeaways, Substack Notes, Bluesky), linking back via `firstComment`.

### 3. Cold-Start Day-1 Onboarding
1. If `list_posts` is empty, call `import_history({ platform, limit: 20 })` on the user's primary signed-in platforms (`x`, `linkedin`, `reddit`, `substack`).
2. Analyze their real writing style and call `manage_brand_voice({ action: "set", ... })` to save tone, style rules, banned phrases, and `expectedAccounts` (wrong-account guard).

### 4. Bidirectional Engage & High-Intent Lead Discovery
- **Reply to own readers**: Call `get_post_comments({ unrepliedOnly: true, refresh: true })` → propose authentic replies → post or draft approved ones via `draft_reply`.
- **Find buyer-intent discussions**: Call `search_posts({ platform: "reddit" | "x" | "linkedin" | "substack", query, subreddit?, sort: "recent" })` → rank top threads → call `read_thread({ platform, url })` → craft genuinely helpful, non-spammy replies with `draft_reply`.

### 5. Swipe File & Evergreen Growth Loop
- **Swipe-to-Original**: Call `list_ideas({ kind: "swipe" })` (users clip posts in-browser with `Alt+Shift+S`) + `manage_brand_voice({ action: "get" })` → borrow only hook/pacing structure, never wording.
- **Weekly Retrospective**: Call `get_post_metrics({ sinceDays: 14, sortBy: "views" })` + `list_posts({ evergreenOnly: true })` → compare top 3 vs bottom 3 posts → queue next week's campaign and recycle top evergreen winners with fresh angles.

## Tool Quick Reference (22 Tools)

| Category | Tools |
|---|---|
| **Discovery & Preflight** | `list_platforms`, `check_post_preflight` |
| **Publishing** | `publish_post` (`variants`, `thread`, `firstComment`, `flair`, `linkUrl`, `documentPdf`, `evergreen`), `publish_article`, `publish_video` (up to 2 GB local), `extract_article` |
| **Schedule & Ledger** | `manage_schedule` (`upsert` \| `reschedule` \| `cancel` \| `push_to_tabs`), `list_posts`, `update_post_record`, `get_post_metrics`, `export_ledger` |
| **Voice & Cold Start** | `manage_brand_voice` (`get` \| `set` \| `list` \| `delete`), `import_history` |
| **Engage & Listen** | `draft_first_comment`, `get_post_comments`, `draft_reply`, `quote_post`, `search_posts`, `read_thread` |
| **Swipe & Ideas** | `save_idea`, `list_ideas`, `delete_idea` |

**MCP Resources**: `posttab://voice-profile`, `posttab://top-posts`, `posttab://platform-rules`  
**Built-in Prompts**: `launch_from_git_diff`, `repurpose_article_campaign`, `weekly_metrics_retrospective`, `find_and_reply_leads`, `turn_swipe_into_post`, `adapt_variants`
