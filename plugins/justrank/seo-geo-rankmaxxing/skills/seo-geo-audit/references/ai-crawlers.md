# AI and search bot access

| robots.txt token | What it controls |
|---|---|
| Googlebot | Google Search, including AI features in Search |
| Bingbot | Bing and the answers built on its index |
| Applebot | Apple search features |
| OAI-SearchBot | being shown in ChatGPT search |
| ChatGPT-User | fetches made for a user in ChatGPT |
| GPTBot | OpenAI model training |
| Claude-SearchBot | Claude search results |
| Claude-User | fetches made for a user in Claude |
| ClaudeBot | Anthropic model training |
| PerplexityBot | Perplexity search index |
| Perplexity-User | fetches made for a user in Perplexity |
| Google-Extended | Gemini training and grounding; a token only, no separate crawler; does not affect Search |
| Applebot-Extended | Apple model training; a token only |
| CCBot | Common Crawl corpus |

Vendors change names and behaviour: confirm against their current documentation when it matters.

## Judging

- Blocking search and user fetch bots removes the site from those answers: a problem, P1 or P2.
- Blocking training bots only is a business choice. State it, do not score it as a fault.
- Some user triggered fetchers may not follow robots.txt.

## CDN and WAF blocks

robots.txt can allow a bot that the firewall still turns away. Compare `fetch.py --as browser` with
each bot: a 403, 429, 503 or challenge page, or a much smaller `text_len`, is a finding. Name the
status code and `server` header.

**Limit of this test:** the script only sends the bot's user agent from your address. Firewalls that
verify bot IPs may reject it while letting the real bot through, and may also let it through while
treating the real bot differently. Report "a request presenting itself as X was refused" and ask the
owner to confirm in the CDN or server logs. The setting to check is usually a "block AI bots",
bot fight or managed challenge rule.

## Different content for bots

Large differences in status, title or text between the browser and bot requests mean cloaking,
a paywall or a firewall page. Small differences (tokens, timestamps) are normal.

## Content signals

`Content-Signal: search=yes, ai-input=yes, ai-train=no` in robots.txt states allowed uses. It is a
declaration, not an access control. Report whether it exists and what it says.

## llms.txt

A proposed Markdown summary at `/llms.txt`. Major engines have not confirmed using it, so its absence
is P3 at most. If present, check it answers 200 as text and its links work.
