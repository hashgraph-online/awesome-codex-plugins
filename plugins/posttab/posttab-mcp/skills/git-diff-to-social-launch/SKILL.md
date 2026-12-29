---
name: git-diff-to-social-launch
description: Turn recent git commits, pull requests, git diff, or CHANGELOG.md into native, platform-tailored product launch posts across X (thread + first comment), LinkedIn, Reddit, Bluesky, Threads, and Substack Notes using PostTab MCP. Use whenever a developer says "announce this release", "turn my git diff into launch posts", "write build-in-public updates from recent commits", or "ship a changelog to social media".
---

# Git Diff to Multi-Platform Social Launch (via PostTab MCP)

Convert concrete code changes and release notes into high-signal, developer-authentic launch posts — zero marketing fluff, zero API keys — delivered straight into your real logged-in browser tabs via `posttab-mcp`.

## Prerequisites

- **PostTab MCP server:** `claude mcp add posttab -- npx -y posttab-mcp` (Node.js 22.13+)
- **PostTab browser extension:** Install 1-click from the [Chrome Web Store](https://chromewebstore.google.com/detail/ojocbpdkpjdgldocigehjodijopkifba), or download the standalone ZIP from `https://posttab.app/download` (Chrome 116+, Arc, Brave, Edge, Vivaldi, Dia).

## Step-by-Step Workflow

1. **Extract Real Engineering Substance**
   - Inspect the user's requested commit range (`git log -n 10 --stat`, `git diff`, PR summary, or `CHANGELOG.md`).
   - Identify **1 concrete user-facing outcome**, **1 interesting technical tradeoff or benchmark**, and **1 clear call to action** (repo URL, docs, or release link).
   - Skip vague hype phrases ("excited to announce", "game-changer", "revolutionize").

2. **Check Connected Platforms, Plan & Voice**
   - Call `list_platforms` to verify `extensionConnected: true`, `plan`, `features`, and `signedInPlatforms`.
   - **Pro / Lifetime (`features.contentManagement === true`):** Call `manage_brand_voice({ action: "get" })` (or read `posttab://voice-profile`) to match the user's saved voice and `doNots`.
   - **Free plan (`features.contentManagement === false`):** Skip `manage_brand_voice` (Pro-only) and infer voice directly from the current repo (`README.md`, recent commits, changelog) or any reference text / product intro the user shares.

3. **Craft Native Per-Platform Variants (One Batch)**
   Prepare ONE `publish_post` (or `manage_schedule` `upsert`) call with platform-native `variants`:
   - **`x`**: 2–5 segment native `thread`. Segment 1 leads with the exact problem + metric/result (no link in main body). Put the release URL in `firstComment`.
   - **`linkedin`**: `<200`-char hook before the `...more` fold, blank line, 3–4 short scannable lines explaining why the architecture mattered, optional `documentPdf` carousel, release URL in `firstComment`.
   - **`reddit`**: Honest builder breakdown with explicit `subreddit`, concise non-clickbait `title` (`<=300` chars), optional `flair`, concrete implementation details, and zero hype.
   - **`bluesky`**: Tight developer-focused summary (`<=300` chars) or 2–3 segment `thread`.
   - **`threads` / `substack` (Notes)**: Short conversational takeaway (`<=500` chars on Threads) focused on the lesson learned.

4. **Run Offline Preflight Before Touching the Browser**
   - Call `check_post_preflight` on the full batch.
   - Fix every error or warning (character overflow, LinkedIn fold truncation, outbound links in main X/LinkedIn body, missing subreddit).

5. **Publish or Schedule**
   - For immediate publishing (Free & Pro), call `publish_post` (pass `mode: "draft"` if the user asks to preview before sending; otherwise uses default `auto_publish` with graceful fallback to `draft_ready`). If any immediate delivery needs login or fails, retry with `manage_schedule({ action: "push_to_tabs", postId })`.
   - For a multi-day launch week (Pro), call `manage_schedule({ action: "upsert", campaignId: "<release-slug>", ... })` to plan Day 1–5 without opening browser tabs yet.
   - Report back each platform's status (`published` / `scheduled` / `draft_ready`), `publishedUrl`, and any warnings.
