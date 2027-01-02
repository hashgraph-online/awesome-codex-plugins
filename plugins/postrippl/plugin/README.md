# Postrippl for Claude, ChatGPT and other AI agents

Schedule and publish social media posts by asking your agent. [Postrippl](https://postrippl.com?utm_source=github) posts to Instagram, TikTok, X, YouTube, LinkedIn, Facebook, Threads, Pinterest, Bluesky and Discord.

[![Postrippl MCP connector](https://glama.ai/mcp/connectors/com.postrippl/postrippl/badges/score.svg)](https://glama.ai/mcp/connectors/com.postrippl/postrippl)

[What you can ask](#what-you-can-ask) · [Install](#install) · [What it can post](#what-it-can-post) · [Tools](#tools-and-skills) · [Privacy](#data-and-privacy)

<img src="https://postrippl.com/email/ask-your-agent.jpg" alt="Three food photos attached to a Claude chat with the message: Post these on Friday at 8" width="840">

## What you can ask

- "Schedule this for tomorrow at 9am on X and LinkedIn: ..."
- "Post ./screenshots/launch.png to Instagram with a caption about the new calendar."
- "Plan a week of LinkedIn posts about our spring menu, one a day at 8am."
- "Turn this changelog into a thread for X and Bluesky."
- "Share this photo as an Instagram Story tonight at 6."
- "Move tomorrow's LinkedIn post to Friday at 10am."
- "The TikTok post failed. Try it again."

In Claude and ChatGPT, the answer is a card with the post, its time and its accounts:

<img src="https://postrippl.com/directory/claude/01-schedule-post.png" alt="A card in the chat: a coffee shop's post with two photos, scheduled for Friday at 9:00 AM on Instagram, X, Threads, Facebook and Bluesky" width="688">

## Install

There is no API key to copy. You sign in to Postrippl in your browser and approve access once.

| Agent | How to add Postrippl |
|---|---|
| **Claude** (web, desktop, phone, Cowork) | [Add to Claude](https://claude.ai/directory/connectors/postrippl), then click **Connect** |
| **ChatGPT** | [Add to ChatGPT](https://chatgpt.com/plugins/plugin_asdk_app_6b04329b2ac8819189147f3aea689916), then click **Install plugin** |
| **Claude Code** | [Two commands](#claude-code) |
| **Codex** | [Three commands](#codex) |
| **Grok Build** (formerly Cursor) | [Add to Grok Build](https://cursor.com/en-US/install-mcp?name=postrippl&config=eyJ1cmwiOiJodHRwczovL3Bvc3RyaXBwbC5jb20vYXBpL21jcCJ9), or [one command](#grok-build) in the terminal |
| **GitHub Copilot** | [Guide](https://postrippl.com/guides/github-copilot?utm_source=github) |
| **Hermes Agent** | [Two commands](#hermes-agent) |
| **Kimi Code** | [Three commands](#kimi-code) |
| **Antigravity** | [One command](#antigravity) |
| **Grok, Grok Bot, Perplexity, Manus, Muse, OpenClaw, Rakazo** | [Pick your guide](https://postrippl.com/guides?utm_source=github) |
| **Any other MCP client** | Add `https://postrippl.com/api/mcp` as a remote (HTTP) server |

### What you need

- A Postrippl account with a plan. Every plan starts with a 7-day free trial, card required: [start here](https://postrippl.com/signup?utm_source=github) or [compare plans](https://postrippl.com/pricing?utm_source=github).
- At least one social account connected in Postrippl. Your agent can't connect one for you.

### Claude Code

```
/plugin marketplace add postrippl/plugin
/plugin install postrippl@postrippl
```

Then run `/mcp`, pick `plugin:postrippl:postrippl` and sign in.

### Codex

```sh
codex plugin marketplace add postrippl/plugin
codex plugin add postrippl@postrippl
codex mcp login postrippl
```

To add only the MCP server, without the skills: `codex mcp add postrippl --url https://postrippl.com/api/mcp`.

### Grok Build

```sh
grok mcp add --transport http postrippl https://postrippl.com/api/mcp
```

Then run `/mcps` in `grok`, pick `postrippl` and press `i` to sign in.

### Hermes Agent

```sh
hermes plugins install postrippl/plugin/hermes --enable
hermes mcp login postrippl
```

You need Hermes 1.0.0 or newer. More in [`hermes/`](hermes).

### Kimi Code

```
/plugins install https://github.com/postrippl/plugin
/reload
/mcp-config login postrippl
```

### Antigravity

```sh
agy plugin install https://github.com/postrippl/plugin
```

Then open `/plugin` in `agy` to sign in. For the app, follow the [guide](https://postrippl.com/guides/antigravity?utm_source=github).

## What it can post

| Platform | Posts | Photos in one post |
|---|---|---|
| Instagram | Photos, carousels, Reels, Stories (Business or Creator account) | 20 |
| TikTok | Videos and photo carousels, or send to your TikTok drafts | 35 |
| X | Text, photos, video, threads, first comment | 20 |
| YouTube | Shorts | Video only |
| LinkedIn | Text, photos, video, PDF carousels, first comment (personal profile) | 20 |
| Facebook | Text, photos, video (Pages) | 10 |
| Threads | Text, photos, video | 20 |
| Pinterest | Image, carousel and video Pins, on the board you choose (Business account) | 5 |
| Bluesky | Text, photos, video, threads, first comment | 10 |
| Discord | Messages with photos or a video, in the channel you choose | 10 |

A post can have photos and videos together: Instagram and Threads publish them all, YouTube gets the first video, and the other platforms get only the photos. When a post has more photos than a platform allows, that platform gets the first ones.

Your agent can also:

- write a different caption for each platform
- schedule up to 20 posts in one go
- save a post as a draft for you to check in Postrippl
- change the text, time, photos or accounts of a post that hasn't gone out yet
- tell you why a post failed, and publish it again only where it failed
- use a photo or video you already have in Postrippl

It can't answer comments or messages, and it has no analytics.

## Tools and skills

The MCP server at `https://postrippl.com/api/mcp` has these tools:

| Tool | What it does |
|---|---|
| `list_social_accounts` | Lists your connected accounts, your account groups and your Pinterest boards |
| `get_scheduling_limits` | Shows how many more posts each platform can take around a time |
| `create_post` | Publishes a post now, schedules it or saves it as a draft |
| `create_bulk_posts` | Schedules up to 20 posts: all of them, or none if one has a problem |
| `list_posts`, `get_post` | Show your posts, and what happened on each platform |
| `update_post` | Changes a scheduled post or a draft |
| `retry_post` | Publishes a failed post again, only on the accounts where it failed |
| `delete_post` | Deletes a post from Postrippl. A post that is already live stays on the platform |
| `upload_media` | Opens a file picker in the chat (Claude and ChatGPT) |
| `request_media_upload` | Gives agents that run on your computer a link to upload local files |
| `list_media` | Finds photos and videos you already have in Postrippl |

The plugin adds three skills, which tell the agent how to use those tools well:

- `schedule`: checks your accounts and limits, writes a caption per platform, attaches your files, and shows you the post before it goes out.
- `plan-week`: turns a topic or a brief into a series of posts, agrees on the plan with you, then schedules it in one go.
- `get-started`: checks which accounts are connected and writes a first post with you.

## Data and privacy

- **It can post in public.** The tools publish, schedule, edit and delete posts on the accounts you connected. The skills tell the agent to show you the text, accounts, media and time, and to wait for your yes.
- The MCP server at `postrippl.com` receives what you ask your agent to post: captions, times, the accounts to post to, and media links. It also returns your connected accounts (platform, username, profile link) and your posts.
- When you attach a file from your computer, the `schedule` skill uploads it with an HTTP PUT to a short-lived signed URL that Postrippl returns. That URL points to Postrippl's media storage on Cloudflare R2, not to postrippl.com itself. Files never attached to a post are deleted after 24 hours.
- Posts and media are kept while your Postrippl account is open. See the [privacy policy](https://postrippl.com/privacy-policy) and the [terms](https://postrippl.com/tos).

## Files

| Path | What it is |
|---|---|
| `.claude-plugin/` | Claude Code manifest and marketplace |
| `.cursor-plugin/plugin.json` | Grok Build manifest (Grok Build still reads this folder name) |
| `.mcp.json` / `mcp.json` | The MCP server, for Claude Code / Grok Build |
| `skills/` | The three skills |
| `hermes/` | The Hermes Agent plugin, with its own copy of the skills |
| `kimi.plugin.json` | Kimi Code manifest |
| `rakazo/` | Rakazo manifest and MCP server |
| `.antigravity-plugin/`, `mcp_config.json`, `assets/logo.png` | Google Antigravity manifest, MCP server and logo |

## Help

Write to [support@postrippl.com](mailto:support@postrippl.com), or [open an issue](https://github.com/postrippl/plugin/issues).

## License

MIT
