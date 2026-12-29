---
name: social-listening-lead-finder
description: Find high-intent discussions on Reddit, X (Twitter), LinkedIn, and Substack, monitor unanswered comments on your own posts, and craft genuine, non-spammy replies or quote posts using PostTab MCP. Use whenever the user asks to "find people talking about X on Reddit or X", "do social listening for leads", "check my unread post comments", or "reply to high-intent threads".
---

# Social Listening & High-Intent Lead Engagement (via PostTab MCP)

Discover real buyer-intent conversations across Reddit, X, LinkedIn, and Substack using your logged-in browser session — then respond with genuinely helpful, context-aware answers that build trust without triggering spam filters.

## Prerequisites

- **PostTab MCP server:** `claude mcp add posttab -- npx -y posttab-mcp` (Node.js 22.13+)
- **PostTab browser extension:** Install 1-click from the [Chrome Web Store](https://chromewebstore.google.com/detail/ojocbpdkpjdgldocigehjodijopkifba), or download the standalone ZIP from `https://posttab.app/download` (Chrome 116+, Arc, Brave, Edge, Vivaldi, Dia).
- **Plan note:** `search_posts`, `read_thread`, `get_post_comments`, `draft_reply`, and `quote_post` require a PostTab Pro or Lifetime plan.

## Rate-Limit & Anti-Spam Guardrails (Mandatory)

- **Respect built-in cooldowns:** `search_posts` and `get_post_comments(refresh: true)` have a **5-minute cooldown per platform** (max 20 search results). Never retry in a tight loop.
- **Stop on login/challenge walls:** If any tool reports a login wall or verification prompt, pause immediately and ask the user to sign in manually.
- **Zero spam / zero unsolicited hard pitches:** Always answer the person's actual question first. On Reddit (especially new or low-karma accounts), keep replies 100% helpful with zero promotional links unless directly asked.

## Step-by-Step Workflow

1. **Check Connection & Brand Voice**
   - Call `list_platforms` to confirm `extensionConnected: true`, Pro/Lifetime access, and signed-in platforms.
   - Call `manage_brand_voice({ action: "get" })` so replies match the user's real technical voice.

2. **Clear Unanswered Comments on Own Posts First**
   - Call `get_post_comments({ unrepliedOnly: true, refresh: true })`.
   - Summarize unanswered reader questions and propose concise, thoughtful replies.

3. **Search High-Intent Discussions**
   - Call `search_posts` on target platforms (`reddit`, `x`, `linkedin`, `substack`) using concrete pain-point queries (competitor names, API pricing frustrations, workflow bottlenecks; include `subreddit` on Reddit and `sort: "recent"`).
   - Filter out low-signal or stale posts; select the top 3–5 highest-intent threads.

4. **Read Full Context Before Drafting Any Reply**
   - Always call `read_thread({ platform, url, maxComments: 15 })` before writing a reply so you understand the OP's constraints and avoid repeating existing comments.
   - Verify the author and thread topic carefully before responding.

5. **Draft & Deliver Replies Safely**
   - Present the shortlisted threads and proposed replies to the user first. `draft_reply` and `quote_post` default to `mode: "draft"` for human review; pass `mode: "auto_publish"` only when the user explicitly requests immediate submission.
   - For high-performing posts worth remembering as structural inspiration, save them via `save_idea({ kind: "swipe", platform, sourceUrl, body, notes })`.
