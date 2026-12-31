---
name: social-publishing
description: "Publish, schedule, and manage posts on the user's own connected social accounts (TikTok, Instagram, Facebook, Threads, X, LinkedIn, Pinterest, Bluesky, Mastodon, Tumblr, Telegram) through Content Distributor. Use when the user wants to post or cross-post content, schedule posts, check whether a post went out, see analytics, or reply to comments and direct messages."
---

# ZHITONG 内容分发 / Content Distributor

MCP (Streamable HTTP): https://app.xingyuzhitong.com/api/agent/mcp

先调用 `get_usage_guide`（可先读 MCP 初始化说明），以线上手册为准。REST 客户端请读取[完整指南 / Full usage guide](https://app.xingyuzhitong.com/api/agent/v1/guide)。
Start with `get_usage_guide` or the MCP initialization instructions. Use the live guide as the source of truth.

## 发帖前核对表 / Pre-publish checklist

1. 核对工作区与账号 / Verify workspace and accounts
2. 分填正文与话题 / Separate body and hashtags
3. 素材只传一次，一条帖子选上所有账号，再补平台字段 / Upload once, one post for all accounts, then platform fields
4. 选择时间或队列 / Choose a time or queue
5. 先预检，再补齐字段 / Dry-run and fill in fields
6. 能不问就不问 / Ask the user only when needed

能自己办的不问用户（账号明确时的选择、素材、标题标签封面、没说时间就立即发、handledBy 为 agent 的错误）。TikTok 的可见范围、评论/合拍/拼接、商业及音乐声明和 YouTube 的可见范围、儿童受众由你按用户说过的话填写；账号记住的习惯自动补上，用户说“以后都这样发”时 publish_post 传 rememberSettings:true；还不知道的才问，一次问完（askUser），不要让用户去网页。用户自己要求发这条内容、或回复了你的问题，就算同意发布，不要再确认一遍。删除、回复、发私信，以及发布用户没看过的内容，先取得明确确认。

Don't ask the user about what you can handle (the account when obvious, media, titles, tags, covers, publishing now when no time is given, handledBy agent errors). Set TikTok visibility, comment/Duet/Stitch, commercial and music disclosures, and YouTube visibility and Made for Kids yourself from what the user said; saved account habits fill in automatically, and rememberSettings:true on publish_post saves new ones; ask only for what is still unknown, once (askUser), never via the web page. The user's request to publish this content, or their reply, is the approval; don't ask again. Get explicit confirmation before deleting, replying, sending direct messages, or publishing content the user hasn't seen.
