<!-- claude-package:omit -->
<p align="center">
  <img src="assets/publora-skills-hero.png" alt="Publora skills: post to ten social networks from Claude Code, Codex, Cursor or OpenClaw through the Publora MCP server" width="900" />
</p>
<!-- /claude-package:omit -->

# Publora Skills: post to 10 social networks from your AI agent

<!-- claude-package:omit -->
<p align="center">
  <img src="https://img.shields.io/github/v/release/publora/skills?color=0F766E&label=release" alt="Latest release">
  <img src="https://img.shields.io/badge/MCP_tools-21-0F766E" alt="21 MCP tools">
  <img src="https://img.shields.io/badge/Claude_Code-Compatible-D97757?logo=anthropic&logoColor=white" alt="Claude Code compatible">
  <img src="https://img.shields.io/badge/Codex-Compatible-111827" alt="Codex compatible">
  <img src="https://img.shields.io/badge/License-MIT-22C55E.svg" alt="MIT License">
  <img src="https://img.shields.io/github/stars/publora/skills?style=social" alt="GitHub stars">
</p>
<!-- /claude-package:omit -->

**Official skills from the Publora team.** Nine `SKILL.md` files that teach Claude Code, Codex, Cursor, OpenCode, OpenClaw or any skills-aware agent how to publish and schedule posts on LinkedIn, X, Instagram, Threads, TikTok, YouTube, Facebook, Bluesky, Mastodon and Telegram through the [Publora MCP server](https://docs.publora.com/mcp/client-setup).

Create drafts and schedule posts through your agent. One integration instead of ten platform APIs, each with its own auth, media pipeline and rate limits.

<!-- claude-package:only (Claude plugin package only; ignore this block elsewhere)
## Sign in

This plugin brings its own Publora connection. The first time a Publora tool
runs, Claude asks you to sign in to Publora with OAuth; no API key is needed.

If you connected Publora to Claude before, you may now have two Publora
connections. Keep the one signed in to the account you want and remove the
other. There is no need to delete credentials or disconnect social accounts.
-->
<!-- claude-package:omit -->
## Install

**Using Claude?** Install from the connectors directory — no API key, no config: [claude.ai/directory/publora](https://claude.ai/directory/publora)

For every other agent, connect as below.
Clients that cannot sign in through the browser need an API key from
[app.publora.com/dashboard/api](https://app.publora.com/dashboard/api).

| Client | How |
|---|---|
| **Claude** (web, desktop, mobile) | [claude.ai/directory/publora](https://claude.ai/directory/publora), select Connect. OAuth, no key |
| **Claude Code** | `claude mcp add --transport http --scope user publora https://mcp.publora.com/mcp`, then `/mcp` to sign in. No key needed |
| **Claude Code** (plugin) | `/plugin marketplace add publora/skills` |
| **Claude Desktop** | Install from the directory like the web app; no config file ([details](https://docs.publora.com/mcp/client-setup)) |
| **Any agent** (skills CLI) | `npx skills add publora/skills` |
| **Codex** | add `publora/skills` as a marketplace, then install the `publora-skills` plugin |
| **Cursor** | Settings, MCP, add `https://mcp.publora.com` ([guide](https://docs.publora.com/guides/cursor-ai)) |
| **OpenClaw** | [docs.publora.com/mcp/openclaw](https://docs.publora.com/mcp/openclaw) |
| **OpenCode** | add the server to `opencode.json`, run `opencode mcp auth publora`, then `npx skills add publora/skills -a opencode` ([steps](#opencode)) |

### OpenCode

1. Add the Publora server to `opencode.json` in your project:

   ```json
   {
     "mcp": {
       "publora": {
         "type": "remote",
         "url": "https://mcp.publora.com"
       }
     }
   }
   ```

2. Sign in to Publora with OAuth: `opencode mcp auth publora`. No API key needed.
3. Run `npx skills add publora/skills -a opencode` from the project directory.
   When prompted, choose **Select All**, then **Project**, and confirm. OpenCode
   finds all nine skills in `.agents/skills/`.

Restart OpenCode after these steps; it reads its config and skills at startup.

### Existing Claude Code connections

If you previously connected to `https://mcp.publora.com` without `/mcp`, installing
this plugin can leave two Publora servers. Claude treats the two URL paths as
different endpoints even though both work on Publora.

Check `/mcp` or `claude mcp list` and choose which account and authentication you
want to keep:

- **Keep your manual connection:** change its URL to
  `https://mcp.publora.com/mcp` in the same local, project or user scope, preserving
  its authentication settings. Sign in again if requested. Claude combines it
  with the plugin's matching endpoint; do not add another entry.
- **Use the bundled OAuth connection:** sign in to the intended Publora account
  through the plugin, verify it is the account you want, then remove only the old
  manual server entry from the scope where it was configured. Do not delete
  credentials or disconnect social accounts as part of this cleanup.

Restart the session and check that only one Publora connection remains.
<!-- /claude-package:omit -->

The free Starter plan covers every platform except X. Current limits and pricing: [publora.com/pricing](https://publora.com/pricing).

## The 9 skills

| Skill | Use it when | It never |
|---|---|---|
| [`linkedin-post`](./skills/linkedin-post/SKILL.md) | the user wants a LinkedIn post, a multi-image grid, a PDF document or an @mention | builds a swipeable carousel, which the API reserves for sponsored content |
| [`linkedin-analytics`](./skills/linkedin-analytics/SKILL.md) | the user asks how a post or the account performed, or wants to react, comment or reshare | calls an MCP tool for LinkedIn statistics: the server has none |
| [`x-post`](./skills/x-post/SKILL.md) | the user wants a tweet or a thread auto-split past 280 characters | works on the free plan, since X API costs are passed through |
| [`threads-post`](./skills/threads-post/SKILL.md) | the user wants a Threads post, a multi-part chain or an image carousel | splits content over 500 characters into a connected chain of replies; `---` lines set the breaks |
| [`instagram-post`](./skills/instagram-post/SKILL.md) | the user has a JPEG, a carousel, a Reel or a Story and a Business account | sends PNG, or posts text with no media |
| [`tiktok-post`](./skills/tiktok-post/SKILL.md) | the user has a vertical video for TikTok | promises a public post from an unaudited app, where everything lands private |
| [`telegram-post`](./skills/telegram-post/SKILL.md) | the user wants a channel or group post through a bot | exceeds the 1,024-character media caption or the 50 MB bot video ceiling |
| [`bluesky-post`](./skills/bluesky-post/SKILL.md) | the user wants a 300-character Bluesky post with alt text | uses the account password instead of an app password |
| [`social-post`](./skills/social-post/SKILL.md) | the user targets YouTube, a Facebook Page or Mastodon | posts to a personal Facebook profile, which the API forbids |

## How it works

The MCP server exposes **22 tools**:

**Posts** `create_post`, `get_post`, `update_post`, `delete_post`, `list_posts`

**Media** `attach_media`, `get_upload_url`, `complete_media`, `delete_media`, `prune_media_reference`

**Account and connections** `account_context`, `list_connections`

**Engagement counts** `post_stats`, `profile_stats` — Instagram, Threads, YouTube, Mastodon and Bluesky, on plans with analytics

**LinkedIn engagement** `linkedin_create_reaction`, `linkedin_delete_reaction`, `linkedin_create_comment`, `linkedin_delete_comment`, `linkedin_create_reshare`, `linkedin_list_mentionables`, `linkedin_company_lookup`, `linkedin_person_lookup`

Clients also list 53 `company_*` tools (75 in total). They cover Agency client work and Company account administration; access follows your Company account type and role.

The skills in this repository cover personal posts only. For Agency client posts, use the `company_*` tools and follow the [Agency quickstart](https://docs.publora.com/guides/agency-quickstart); personal tools and connection IDs do not reach client Workspaces.

Full signatures: [docs.publora.com/mcp/tools-reference](https://docs.publora.com/mcp/tools-reference).

Three things worth knowing before your agent writes its first call:

- **Media in one call.** Pass up to 10 public https `mediaUrls` to `create_post`. Publora downloads them server-side and attaches them *before* validation, so you can attach media and schedule in a single request instead of running the four-step upload flow.
- **Draft or schedule.** Omit `scheduledTime` and you get a draft. Send a future ISO 8601 UTC time to schedule. A time five or more minutes in the past is rejected.
- **Platform IDs are not guessable.** Call `list_connections` and copy the `platformId` values verbatim.

These skills do not enforce a separate preview or approval step before scheduling
or publishing. Whether a confirmation prompt appears depends on the agent and
client settings and instructions.

### What the server's tools can do

The Publora server acts on your connected social accounts and your Publora
account, so some of its tools change things outside the chat:

- **Publish and send.** `create_post` saves a draft, schedules a post, or
  publishes it right away (`publishNow`) on the networks you choose, and
  `update_post` changes or reschedules it. `linkedin_create_comment`,
  `linkedin_create_reaction` and `linkedin_create_reshare` comment, react and
  reshare on LinkedIn as you. For Agency clients, `company_create_post` and
  `company_update_post` create and edit posts, and `company_schedule_post`,
  `company_reschedule_post` and `company_unschedule_post` publish or schedule
  them on client channels, move them, or take them off the schedule.
  `company_request_post_approval` and
  `company_retry_approval_notification` send a post to an approver,
  `company_invite_member` and `company_resend_invitation` send invitation
  emails, and `company_create_webhook` sends post events to a URL you set.
- **Delete.** `delete_post`, `delete_media`, `company_delete_post` and
  `company_delete_media` delete posts and media. `linkedin_delete_comment` and
  `linkedin_delete_reaction` remove your LinkedIn comments and reactions.
  `company_delete_webhook` deletes a webhook.
- **Change access.** On Company accounts, tools invite, accept and revoke
  invitations and remove team members (`company_invite_member`,
  `company_accept_invitation`, `company_revoke_invitation`,
  `company_offboard_member`), change Workspace permissions
  (`company_set_workspace_grant`), transfer account ownership
  (`company_transfer_ownership`), create, rotate and revoke channel connection
  links (`company_generate_connection_link`, `company_rotate_connection_link`,
  `company_revoke_connection_link`), rotate webhook signing secrets
  (`company_regenerate_webhook_secret`), disconnect channels
  (`company_disconnect_channel`), and create and archive Workspaces
  (`company_create_workspace`, `company_archive_workspace`). Each one needs the
  matching role on the Company account.
- **Payments.** None of the tools make payments.

<!-- claude-package:omit -->
## REST fallback

Every MCP tool has a REST twin at `https://api.publora.com/api/v1`, authenticated with the `x-publora-key` header rather than a bearer token. Some things are REST only, including LinkedIn statistics. The per-platform `platformSettings` block that controls Instagram video type, TikTok privacy, YouTube visibility, Telegram delivery flags and Threads reply control works over both: the MCP `create_post` and `update_post` tools accept it too.

```bash
curl -X GET "https://api.publora.com/api/v1/platform-connections" \
  -H "x-publora-key: sk_your_api_key"
```

Full reference: [docs.publora.com](https://docs.publora.com).
<!-- /claude-package:omit -->

## FAQ

**Does X work on the free plan?**
No. X requires a paid plan because the X API bills per call. Every other platform works on the free Starter plan.

**Can I post a swipeable carousel to LinkedIn?**
Not through the API, which reserves organic carousels for sponsored content. Multi-image posts render as a grid. For swipeable multi-page content, attach a PDF document in the Publora editor instead.

**Why did my TikTok video publish as private?**
TikTok forces `SELF_ONLY` for apps that have not passed its audit, whatever `viewerSetting` you send. Ask Publora support about the audited app.

**Why is my Instagram post rejected?**
Instagram's Graph API takes JPEG only, requires a Business account, and refuses text-only posts. PNG uploads fail.

**Can I edit a scheduled post?**
Yes. `update_post` patches `content`, `platforms`, `scheduledTime` and `platformSettings` on a draft or scheduled post, so a typo no longer means deleting and recreating.

**How do I update these skills?**
Run `npx skills add publora/skills` again. <!-- claude-package:omit-line -->
<!-- claude-package:only (Claude plugin package only; ignore this block elsewhere)
Update the plugin to its latest version.
-->
What changed is listed in [CHANGELOG.md](https://github.com/publora/skills/blob/main/CHANGELOG.md) and on the [Releases](https://github.com/publora/skills/releases) page.

## Contributing

Read [CONTRIBUTING.md](https://github.com/publora/skills/blob/main/CONTRIBUTING.md) first. The short version: these skills must not restate facts that live in the API. No prices, no hand-copied platform limits, no tool that is not in the live `tools/list`. CI enforces all three.

<!-- claude-package:omit -->
## Related

- [publora/publora-api-docs](https://github.com/publora/publora-api-docs) is the REST and MCP reference these skills follow
- Content-craft bundles built on top of Publora, one per platform: [linkedin-skills](https://github.com/sergebulaev/linkedin-skills), [x-skills](https://github.com/sergebulaev/x-skills), [instagram-skills](https://github.com/sergebulaev/instagram-skills), [threads-skills](https://github.com/sergebulaev/threads-skills), [tiktok-skills](https://github.com/sergebulaev/tiktok-skills), [facebook-skills](https://github.com/sergebulaev/facebook-skills), [youtube-skills](https://github.com/sergebulaev/youtube-skills)
<!-- /claude-package:omit -->

## License

MIT
