---
name: repurpose-markdown-to-social
description: Repurpose one local Markdown file, blog post, or web URL into canonical long-form articles on X Articles, Substack, Medium, and LinkedIn plus a staggered 5-day derivative social media campaign using PostTab MCP. Use whenever the user asks to "cross-post my blog post", "publish this markdown to Substack and Medium", "repurpose an article into threads and LinkedIn posts", or "turn one essay into a week of social content".
---

# Repurpose 1 Markdown Article into a 5-Day Multi-Platform Campaign (via PostTab MCP)

Turn a single long-form technical post or essay into canonical multi-platform articles plus a full week of native derivative posts — while preserving SEO canonical URLs and platform-native tone.

## Prerequisites

- **PostTab MCP server:** `claude mcp add posttab -- npx -y posttab-mcp` (Node.js 22.13+)
- **PostTab browser extension:** Install 1-click from the [Chrome Web Store](https://chromewebstore.google.com/detail/ojocbpdkpjdgldocigehjodijopkifba), or download the standalone ZIP from `https://posttab.app/download` (Chrome 116+, Arc, Brave, Edge, Vivaldi, Dia).

## Step-by-Step Workflow

1. **Load the Source Article**
   - Read the local Markdown file directly, OR if given a live URL, call `extract_article({ url })` (Pro) to fetch clean Markdown, title, and images through the user's real browser session.
   - Confirm the canonical origin URL (`canonicalUrl`) so syndication to Medium, Substack, and LinkedIn preserves search authority.

2. **Check Connected Platforms, Plan & Voice**
   - Call `list_platforms` to verify `extensionConnected: true`, `plan`, `features`, and `signedInPlatforms`.
   - **Pro / Lifetime (`features.contentManagement === true`):** Call `manage_brand_voice({ action: "get" })` to align tone, style rules, and banned phrases.
   - **Free plan (`features.contentManagement === false`):** Skip `manage_brand_voice` (Pro-only) and match the author's tone directly from the source Markdown article or user context.

3. **Syndicate Long-Form Destinations (`publish_article`)**
   - Target signed-in long-form platforms among `x` (X Articles), `substack`, `medium`, and `linkedin`.
   - Pass `title`, `subtitle`, `markdown`, optional `coverImage`, up to 5 `tags`, `canonicalUrl`, and `campaignId`.
   - Run `check_post_preflight` first; pass `mode: "draft"` if the user asks to preview before publishing.

4. **Plan a Staggered 5-Day Derivative Campaign (`manage_schedule`, Pro) or Publish Day 1 Now (Free)**
   Build 4–5 distinct angles from the article (never copy-paste the same snippet). On Pro, queue them with `manage_schedule({ action: "upsert", campaignId, ... })`; on Free, publish the immediate Day 1 launch post via `publish_post` and present Days 2–5 as a ready-to-post outline:
   - **Day 1 (Launch Summary):** X 4-segment `thread` + LinkedIn `<200`-char hook breakdown; attach the article URL in `firstComment` (with UTM tags if requested).
   - **Day 2 (Contrarian / Core Insight):** Bluesky (`<=300` chars) + Threads (`<=500` chars) + Substack Note highlighting the sharpest single claim.
   - **Day 3 (Tactical Checklist / Diagram):** LinkedIn post (optional `documentPdf` carousel) + X visual post with the most actionable step-by-step snippet.
   - **Day 4 (Community Discussion):** Optional Reddit post in a relevant subreddit with explicit `subreddit`, `title`, and zero hard-sell language (discuss the problem/solution natively inside the post).
   - **Day 5 (Behind-the-Scenes / Metric):** Short reflection post on X and Substack Notes, marked `evergreen: true` if timeless.

5. **Review & Trigger When Ready**
   - Present the full 5-day campaign table (dates, platforms, hooks, canonical/UTM links).
   - On Pro, platforms supporting native scheduling (`x`, `linkedin`, `substack`) accept `scheduleAt` directly; run `manage_schedule({ action: "push_to_tabs" })` whenever the user is ready to open queued items.
