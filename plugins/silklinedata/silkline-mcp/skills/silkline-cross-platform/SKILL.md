---
name: silkline-cross-platform
description: "Compare one keyword, brand or product across Xiaohongshu, Douyin and Weibo (and optionally Bilibili or Zhihu) with Silkline Data: what each platform says, how much engagement it gets, and where the conversation is. Use for brand monitoring, competitor checks, \"what do Chinese users think of X\", or choosing which platform to market on."
---

# Same keyword across platforms

Tools: `search_endpoints`, `call_endpoint`.

## Plan (tell the user before calling)

1. The keyword in Chinese, plus the English name if the brand uses one. Ask when unsure which name people use.
2. The platforms: by default Xiaohongshu, Douyin and Weibo. Find each one's search endpoint with
   `search_endpoints` (`{"query": "search", "platform": "xiaohongshu"}` and so on), and note its price.
3. The size: 20 records per platform is enough for a first read. Say the most it can cost (records x price,
   at least the page minimum, per platform) before you start.

## Fetch

One `call_endpoint` per platform with the same keyword and `limit` 20. Keep each answer's
`meta.charged_usd`. If one platform fails or comes back empty, say so and go on with the others.

## Compare

Put the platforms side by side in one table:

| | Xiaohongshu | Douyin | Weibo |
|---|---|---|---|
| Records | | | |
| Median likes | | | |
| Top post (title, likes, link) | | | |
| Main themes | | | |
| Tone (praise / complaints / neutral) | | | |

Then three to five sentences: where the conversation is largest, what each platform focuses on (Xiaohongshu:
reviews and tips; Douyin: video demos and shopping; Weibo: news and controversies), and anything that
differs between them. Quote two or three posts in Chinese with a short English gloss when the user reads English.

Engagement numbers are not comparable one to one across platforms (Douyin counts are usually far larger):
compare within a platform, rank across them.

End with the total charge.
