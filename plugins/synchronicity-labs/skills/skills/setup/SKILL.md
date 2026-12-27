---
name: setup
description: Connect sync. labs (sync.so) to this agent and get a first lip-synced video. Use when the user explicitly asks to install, set up, connect or get started with sync. labs, when sync. tools are missing or signed out, or for questions about their sync. account, plan or remaining credits. Media requests go to their workflow skill, which links to the same connection steps.
license: MIT
compatibility: Uses the hosted sync. MCP server (https://mcp.sync.so/mcp) or a SYNC_API_KEY.
---

# Set up sync. labs

[sync. labs](https://sync.so) | [Setup guide](https://sync.so/docs/plugins-and-extensions/agent-skills/setup)

Gets a new user from install to a first video in a couple of minutes, starting from a video, link or photo they have. Setup itself never starts paid work.

## Steps

1. **Check the connection.** If sync. tools such as `account_get-context` are available, call `account_get-context` and `account_get-usage`, then go to step 3.
2. **Connect.** Follow [references/connect.md](references/connect.md) for this client: the hosted MCP server with sign-in for most people, an emailed code when you can run commands and the user has no account or prefers not to open a browser, or an API key for scripts and CI. If the client needs a restart to load the server, say so and stop there.
3. **Account.** Say in one line that they're connected and what's available: credits, the free allowance, or the plan's limits (`generationLimits.maxOutputDurationSeconds`, `generationLimits.concurrency`). Don't promote plans. If the user only asked about their account, answer that and stop.
4. **Ask for a video.** In the same message, ask for one thing to start with, not a menu: a video of someone talking, attached or as a TikTok, Instagram, Facebook or short YouTube link they may use. A photo of a person works too. Suggest what to do with it, such as dubbing it into another language or giving the person a new line.
5. **Nothing to hand.** Offer the sync. sample video, `https://assets.sync.so/videos/samples/influencer.mp4`, and ask for a short line for the person in it to say. Pass that link as `videoUrl`.
6. **Make it.** Follow the matching skill: lipsync for new speech, translate-and-dub for another language, talking-photo for a photo. Use the user's own media whenever they have it.

If they ask what else is possible, name what fits: fixing a few spoken words, localizing a set of videos, many videos at once, or building sync. into an app.

## Rules

- Quote before every paid generation and wait for approval.
- If there are no credits or free generations left, say so plainly, and don't start a job that will fail. If the user asks what they can do about it, their billing page is https://sync.so/billing/subscription. Don't recommend a plan.
- Keep the first message short: one line on the account, then the one question.
- Don't offer to draw a character or picture. In a chat app such as ChatGPT, an image made in the chat can't be sent to sync. until the user downloads it and attaches it.
