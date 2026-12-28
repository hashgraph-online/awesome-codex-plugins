# posttab-mcp

**Local-first, browser-native AI social media growth OS (MCP + CLI + Agent Skills + Multi-Browser Extension).**

[![npm version](https://img.shields.io/npm/v/posttab-mcp.svg)](https://www.npmjs.com/package/posttab-mcp)
[![npm downloads](https://img.shields.io/npm/dw/posttab-mcp.svg)](https://www.npmjs.com/package/posttab-mcp)
[![Node.js](https://img.shields.io/badge/node-%3E%3D22.13-brightgreen.svg)](https://nodejs.org)
[![Platforms](https://img.shields.io/badge/platforms-11-4142F5.svg)](https://posttab.app/mcp)
[![Browsers](https://img.shields.io/badge/browsers-Chrome%20%7C%20Arc%20%7C%20Brave%20%7C%20Edge%20%7C%20Vivaldi%20%7C%20Dia-18181b.svg)](https://posttab.app/download)

PostTab gives your AI agent (**Claude Code, Codex, Claude Desktop, Cursor, Windsurf, ChatGPT, OpenClaw**) real logged-in browser tabs to publish, natively schedule, listen, engage, and read back analytics across **11 platforms** — **X (Twitter) & X Articles, LinkedIn, Reddit, Substack, Medium, Threads, Bluesky, YouTube Shorts, TikTok, Instagram, and Facebook** — with **zero social media API keys** and **zero X API fees**.

[Watch 30s Live Demo](https://posttab.app/#demo) · [Website](https://posttab.app) · [Chrome Web Store](https://chromewebstore.google.com/detail/ojocbpdkpjdgldocigehjodijopkifba) · [Standalone ZIP (Multi-Browser)](https://posttab.app/download) · [MCP Docs](https://posttab.app/mcp) · [Agent Skills](https://posttab.app/skill) · [npm](https://www.npmjs.com/package/posttab-mcp) · [Pricing](https://posttab.app/pricing)

[![Watch the 30-second PostTab live demo — publish, attach first comments, and sync local SQLite metrics in real browser tabs](https://posttab.app/demo/posttab-30s-poster.webp)](https://posttab.app/#demo)

> **Click the preview above to watch the 30s live run on [posttab.app/#demo](https://posttab.app/#demo)** — Zero Remote OAuth Proxy · Loopback-only `127.0.0.1:19428` · 30-second Multi-Browser Install (`Chrome`, `Arc`, `Brave`, `Edge`, `Vivaldi`, `Dia`).

---

## Why PostTab

- **Zero Remote OAuth Proxy & zero API keys:** Unlike hosted cloud MCPs that custody third-party OAuth tokens on remote servers, PostTab binds strictly to loopback `ws://127.0.0.1:19428` and operates inside your existing logged-in browser tabs — zero social API keys, zero X API fees, and zero remote OAuth login proxies.
- **30-second Multi-Browser Install:** Install in one click from the [Chrome Web Store](https://chromewebstore.google.com/detail/ojocbpdkpjdgldocigehjodijopkifba) (automatic updates, no Developer Mode needed), or grab the SHA-256 verified standalone MV3 ZIP from [posttab.app/download](https://posttab.app/download) for **Chrome, Arc, Brave, Microsoft Edge, Vivaldi, and Dia** in 30 seconds.
- **11 platforms including no-API destinations:** Ship to **X (Twitter) & X Articles, LinkedIn (including PDF carousels), Reddit (with Flairs), Substack (Articles & Notes), Medium (with `canonicalUrl`), Threads, Bluesky, YouTube Shorts, TikTok, Instagram, and Facebook** — including local video up to **2 GB**.
- **22 MCP tools + CLI + Agent Skills:** Full growth loop (`variants`, native threads, `firstComment` auto-plugs, 5-platform native scheduling, bidirectional comment inbox, social listening via `search_posts`/`read_thread`, Brand Voice profiles, Swipe File `Alt+Shift+S`, and 11-platform metrics readback).
- **Local-first privacy & zero headless browser RAM:** Everything lives locally in `~/.posttab/posttab.db` (SQLite) with no 1 GB headless Chromium process and no cookies uploaded to cloud servers.
- **Direct publish or Draft-First — your choice:** Publishes directly by default (`auto_publish`, with graceful fallback to `draft_ready` if confirmation is blocked), or pass `mode: "draft"` / toggle extension Settings to review every composer tab before clicking Post.

```text
AI Agent ──MCP stdio──▶ posttab-mcp ──ws://127.0.0.1:19428──▶ PostTab Extension ──▶ Real Browser Tabs
   │                         │                                         │              (Chrome/Arc/Brave/
   └─ Agent Skills (SKILL.md)└──── ~/.posttab/posttab.db (SQLite) ◀────┴── URLs & Metrics  Edge/Vivaldi/Dia)
```

---

## Prerequisites

- **Node.js 22.13+** (uses built-in `node:sqlite`; check with `node -v`)
- **Any Chromium 116+ browser** (**Google Chrome, Arc, Brave, Microsoft Edge, Vivaldi, or Dia**) with the [PostTab extension](https://posttab.app/download) installed

---

## Quick Start

### 1. Install the Browser Extension

- **Option A — Chrome Web Store (Recommended, 1-click):** Install directly from the **[Chrome Web Store](https://chromewebstore.google.com/detail/ojocbpdkpjdgldocigehjodijopkifba)** — no Developer Mode required, automatic updates included. Works on Google Chrome and Chromium browsers with Web Store access.
- **Option B — Standalone Multi-Browser ZIP (Fallback / Offline):** Download the SHA-256 verified MV3 package from **[posttab.app/download](https://posttab.app/download)** (for Arc, Brave, Edge, Vivaldi, Dia, or restricted networks), unzip into a permanent folder (e.g. `~/Applications/PostTab`), open `chrome://extensions`, enable **Developer mode**, and click **Load unpacked**.

In that same browser profile, sign in to the social platforms you want to publish to.

### 2. Add `posttab-mcp` to Your AI Agent

#### Claude Code

```bash
claude mcp add posttab -- npx -y posttab-mcp
```

#### Codex

```bash
codex mcp add posttab -- npx -y posttab-mcp
```

#### OpenClaw

```bash
openclaw mcp add posttab -- npx -y posttab-mcp
openclaw mcp probe
```

#### Claude Desktop, Cursor, Windsurf, ChatGPT & JSON-configured MCP Clients

```json
{
  "mcpServers": {
    "posttab": {
      "command": "npx",
      "args": ["-y", "posttab-mcp"]
    }
  }
}
```

Config file locations:
- **Claude Desktop:** Settings → Developer → Edit Config (`~/Library/Application Support/Claude/claude_desktop_config.json` on macOS, `%APPDATA%\Claude\claude_desktop_config.json` on Windows)
- **Cursor:** `~/.cursor/mcp.json` (global) or `.cursor/mcp.json` (project)
- **Windsurf:** `~/.codeium/windsurf/mcp_config.json`

### 3. Install Agent Skills (Recommended)

Give Claude Code, Codex, Cursor, or OpenClaw built-in playbooks for multi-platform threads, git-diff product launches, article repurposing, and social listening:

```bash
npx -y skills add posttab/posttab-mcp
```

This repository ships **4 modular Agent Skills** under [`skills/`](./skills):

| Skill | Path | What It Does |
| --- | --- | --- |
| **`posttab`** | [`skills/posttab/SKILL.md`](./skills/posttab/SKILL.md) | Complete 11-platform social growth OS playbook (all 22 MCP tools, preflight rules, rate limits, voice & analytics). |
| **`git-diff-to-social-launch`** | [`skills/git-diff-to-social-launch/SKILL.md`](./skills/git-diff-to-social-launch/SKILL.md) | Turn recent commits, `git diff`, or `CHANGELOG.md` into native launch posts across X, LinkedIn, Reddit, Bluesky, Threads, and Substack. |
| **`repurpose-markdown-to-social`** | [`skills/repurpose-markdown-to-social/SKILL.md`](./skills/repurpose-markdown-to-social/SKILL.md) | Publish a Markdown article to X Articles, Substack, Medium, and LinkedIn (with `canonicalUrl`) and schedule a 5-day derivative campaign. |
| **`social-listening-lead-finder`** | [`skills/social-listening-lead-finder/SKILL.md`](./skills/social-listening-lead-finder/SKILL.md) | Search X, Reddit, LinkedIn, and Substack for high-intent discussions and craft helpful, non-spammy replies. |

You can also fetch the core skill directly from [`https://posttab.app/SKILL.md`](https://posttab.app/SKILL.md).

### 4. Verify Connection & Unlock Pro (Optional)

Ask your agent:

> "Call PostTab `list_platforms`."

You should see `extensionConnected: true`, your active plan, and the platforms signed in within your browser profile. To unlock **Pro** or **Early Bird Lifetime**, simply sign in to your account at **[posttab.app](https://posttab.app)** in the same browser profile — the extension syncs your plan automatically (no manual license key required).

---

## Supported Platforms (11)

| ID | Platform | Content Kinds | Scheduling | Native Features | Metrics Readback |
| --- | --- | --- | --- | --- | --- |
| `x` | **X (Twitter)** | `post`, `article` (X Articles), `video` | Native (Pro) / Local queue | Thread, FirstComment, Comments, Quote, Search, HistoryImport | Yes |
| `linkedin` | **LinkedIn** | `post`, `article`, `video` | Native (Pro) / Local queue | FirstComment, Comments, Search, HistoryImport, PDF Carousel | Yes |
| `reddit` | **Reddit** | `post` | Local queue | Flair, Link Post, FirstComment, Comments, Search, HistoryImport | Yes |
| `substack` | **Substack** | `post` (Notes), `article` | Native (Pro) / Local queue | FirstComment, Comments, Search, HistoryImport, Canonical URL | Yes |
| `medium` | **Medium** | `article` | Local queue | Canonical URL, Inline Images, Topics | Yes |
| `threads` | **Threads** | `post`, `video` | Local queue | Thread, Quote | Yes |
| `bluesky` | **Bluesky** | `post` | Local queue | Thread, Quote | Yes |
| `youtube` | **YouTube Shorts** | `video` | Native (Pro) / Local queue | Title, Description, Tags, Cover | Yes |
| `tiktok` | **TikTok** | `video` | Native (Pro) / Local queue | Caption, Cover | Yes |
| `instagram` | **Instagram** | `post`, `video` (Reels) | Local queue | Carousel Images, Reels | Yes |
| `facebook` | **Facebook** | `post`, `video` | Local queue | Multi-image Posts, Video | Yes |

---

## MCP Tools (22), Resources (3), Prompts (6) & CLI

### Publishing, Preflight & Extraction

| Tool | Description |
| --- | --- |
| `list_platforms` | Check extension connection, active plan/features, signed-in browser accounts, and platform capabilities. Call first. |
| `check_post_preflight` | Offline platform-rule linter (character limits, LinkedIn 3-line fold hook, outbound-link reach advice, Reddit norms, cross-post spam checks). |
| `publish_post` | Publish or draft short posts with per-platform `variants`, native `thread`, `firstComment` auto-plug, `subreddit`/`flair`/`linkUrl`, images, LinkedIn `documentPdf` carousel, `evergreen`, `scheduleAt`, and `campaignId`. |
| `publish_article` | Publish or draft long-form Markdown articles (`title`, `subtitle`, `markdown`, `coverImage`, `tags`, `canonicalUrl`, `firstComment`, `scheduleAt`) to X Articles, Substack, Medium, and LinkedIn. |
| `publish_video` | Stream local video (**up to 2 GB** via binary WebSocket + IndexedDB) or remote URL (up to 50 MB) to YouTube Shorts, TikTok, Instagram Reels, Facebook, X, LinkedIn, and Threads. |
| `extract_article` | Open a URL in your real browser session and extract clean Markdown, title, and image URLs *(Pro)*. |

### Scheduling, Ledger & 11-Platform Analytics

| Tool | Description |
| --- | --- |
| `manage_schedule` | Plan multi-day campaigns offline without opening tabs (`upsert`), `reschedule`, `cancel`, or launch tabs (`push_to_tabs`). |
| `list_posts` | Query the local SQLite ledger by `status`, `platform`, `campaignId`, `brandId`, `evergreenOnly`, date range, or search text. |
| `update_post_record` | Manually update a delivery's `status`, `publishedUrl`, `publishedAt`, `scheduledFor`, or `notes`. |
| `get_post_metrics` | Read views, likes, replies, reposts, and bookmarks across all 11 platforms. Set `refresh: true` *(Pro)* to re-fetch up to 10 live posts (15-min cooldown/platform). |
| `export_ledger` | Export the publishing ledger as `markdown` or `json` to a local file *(Pro)*. |

### Brand Voice & Cold Start

| Tool | Description |
| --- | --- |
| `manage_brand_voice` | Manage Brand Voice profiles (`get` \| `set` \| `list` \| `delete`) including tone, style rules, banned phrases, CTA, and `expectedAccounts` wrong-account guard *(Pro)*. |
| `import_history` | Import your last 20 published posts & metrics from X, LinkedIn, Reddit, or Substack into SQLite for instant style calibration (10-min cooldown) *(Pro)*. |

### Bidirectional Engagement & Social Listening *(Pro)*

| Tool | Description |
| --- | --- |
| `draft_first_comment` | Open a published post and attach a follow-up auto-plug / UTM link in the first comment. |
| `get_post_comments` | Fetch reader comments on your posts (`unrepliedOnly`, `refresh`, 5-min cooldown). |
| `draft_reply` | Reply to a reader comment or high-intent thread (marks comment replied in local inbox). |
| `quote_post` | Create a quote-post on X, Bluesky, or Threads. |
| `search_posts` | Search Reddit, X, LinkedIn, or Substack for high-intent discussions (max 20 results, 5-min cooldown/platform). |
| `read_thread` | Read the original post and top comments of a Reddit, X, LinkedIn, or Substack thread. |

### Swipe File & Idea Inbox *(Pro)*

| Tool | Description |
| --- | --- |
| `save_idea` | Save a content idea or swipe-file post (also clip directly in browser with `Alt+Shift+S`). |
| `list_ideas` | Filter saved ideas and swipe clips by `kind`, `brandId`, `platform`, `tag`, or keyword. |
| `delete_idea` | Remove an idea or swipe clip from local SQLite. |

### Built-in MCP Resources, Prompts & CLI

- **MCP Resources (3):** `posttab://voice-profile`, `posttab://top-posts`, `posttab://platform-rules`
- **Built-in Prompts (6):** `launch_from_git_diff`, `repurpose_article_campaign`, `weekly_metrics_retrospective`, `find_and_reply_leads`, `turn_swipe_into_post`, `adapt_variants`
- **CLI:** `npx posttab <preflight|schedule|publish|ledger|export|voice|ideas>` for terminal scripts, git hooks, and CI.

---

## Publishing Modes, Scheduling & Media

- **`mode`:** Defaults to `auto_publish` (fills composer and clicks Post/Schedule, gracefully falling back to `draft_ready` if confirmation is blocked). Pass `mode: "draft"` — or set Draft-First in Extension Settings — whenever you want to review tabs before posting.
- **`scheduleAt`:** Future ISO 8601 timestamp with timezone offset (e.g. `2027-01-05T09:00:00-05:00`). On Pro, `x`, `linkedin`, `substack`, `youtube`, and `tiktok` use native platform scheduling; other platforms queue locally with browser reminders.
- **Media (`images`, `coverImage`, `video`, `documentPdf`):** Pass `{ "source": "<path or https URL>", "altText?": "..." }`. Local files stream up to **2 GB** over loopback binary WebSocket + IndexedDB; remote `https://` URLs support up to **50 MB**.

---

## Configuration (Optional)

| Variable | Default | Purpose |
| --- | --- | --- |
| `POSTTAB_BRIDGE_PORT` | `19428` | Loopback WebSocket port (must match extension **Settings & MCP**). |
| `POSTTAB_BRIDGE_TOKEN` | *(unset)* | Optional shared secret between `posttab-mcp` and the extension. |
| `POSTTAB_DB_PATH` | `~/.posttab/posttab.db` | Custom path for the local SQLite ledger (multi-profile isolation supported automatically). |
| `POSTTAB_CONNECT_WAIT_MS` | `12000` | Wait timeout (ms) for extension connection before queueing locally. |

---

## Free vs. Pro

| Feature | Free (`$0`) | Pro (`$19/mo` · `$159/yr` · `$79 Lifetime`) |
| --- | --- | --- |
| Unlimited publishing across all 11 platforms | ✓ | ✓ |
| Threads, per-platform `variants` & First Comment Auto-Plug | ✓ | ✓ |
| Long-form articles & local video up to 2 GB | ✓ | ✓ |
| Standalone Workspace Compose, Live Preview & Preflight Linter | ✓ | ✓ |
| Social Search & Engage Inbox (`search_posts`, `read_thread`, comments, replies, quotes) | — | ✓ |
| 11-Platform Analytics & Metrics Readback (on-demand + passive sync, 14d trends) | — | ✓ |
| Native scheduling (`scheduleAt`), calendar queue & Evergreen recycling | — | ✓ |
| Multi-Brand Voice, 1-Click History Import, Swipe File, `extract_article`, PNG/PDF cards | — | ✓ |
| Local SQLite publishing history & export | 7 days | Unlimited + JSON/MD export |

See full details and 14-day refund policy at **[posttab.app/pricing](https://posttab.app/pricing)**.

---

## Privacy & Security

- **Localhost only:** The WebSocket bridge binds strictly to `127.0.0.1` and rejects arbitrary web origins.
- **Data stays on your machine:** Drafts, posts, media, comments, swipe clips, and analytics live locally in `~/.posttab/posttab.db`.
- **Zero credential collection:** PostTab never reads or transmits your cookies, passwords, or session tokens. The only request to `posttab.app` checks the plan of your signed-in PostTab account.

---

## Troubleshooting

- **`EXTENSION_OFFLINE`:** Confirm your browser is running with the PostTab extension enabled, open the PostTab Workspace popup/page, and check **MCP Connected**.
- **Port in use:** Set `POSTTAB_BRIDGE_PORT` in your MCP config and match it in extension **Settings & MCP**.
- **`login_required`:** Sign in to that platform in the same browser profile and retry (or run `manage_schedule({ action: "push_to_tabs" })`).
- **Pro features locked:** Sign in to **[posttab.app](https://posttab.app)** in the same browser profile so the extension refreshes your plan automatically.

Need help? Check [posttab.app/mcp](https://posttab.app/mcp), [posttab.app/download](https://posttab.app/download), [posttab.app/skill](https://posttab.app/skill), or email [support@posttab.app](mailto:support@posttab.app).

---

## License

The Agent Skills (`skills/`), documentation, and MCP registry manifests in this public repository are licensed under the [MIT License](./LICENSE).

The PostTab browser extension and compiled `posttab-mcp` distribution are proprietary software governed by the [PostTab Terms of Service](https://posttab.app/terms). © 2026 Aibeike Inc. ([posttab.app](https://posttab.app)).
