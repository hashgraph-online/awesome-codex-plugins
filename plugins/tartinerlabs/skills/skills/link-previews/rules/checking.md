---
title: Checking and Refreshing
impact: MEDIUM
tags: testing, cache, stale, debugger, crawler, user-agent, robots, refresh
---

**Rule**: Check a preview by reading the HTML a crawler receives and by sharing the link in the apps that matter. When a preview is stale, refresh the app's cache or change the URL; do not keep editing tags that are already correct.

**Evidence**: Meta's Sharing Debugger triggers a new scrape, and Meta's documentation says images are cached by URL and not updated unless the URL changes. LinkedIn's Post Inspector refreshes the preview for new posts only. Slack's crawler documentation says responses are cached for around 30 minutes, and Discord's says roughly half an hour, refreshed by a new query string. X's last published documentation cached a card for about seven days. Signal's announcement of link previews, and WhatsApp's documentation, describe previews generated on the sender's device when the message is written.

## Tools

| App | How to refresh | Basis |
|---|---|---|
| Facebook, Messenger | Sharing Debugger: `developers.facebook.com/tools/debug` | Documented |
| LinkedIn | Post Inspector: `linkedin.com/post-inspector` | Documented |
| Discord | Wait about 30 minutes, or add a query string | Documented |
| Slack | Wait about 30 minutes; a query string is common practice | Cache documented |
| X | A new URL, or a changed image URL | Last documented |
| Telegram | `@WebpageBot`, or a query string when that fails | Community reports |
| WhatsApp, Signal, Apple Messages | Share the link again; the sender's device fetches it | Documented for Signal |

### When Building

- **Read the served HTML first.** Fetch the page without running scripts and confirm the tags and their values are there.
- **Open the image and video URLs directly** and confirm they load without sign-in, with the right content type.
- **Test on a public URL.** Crawlers cannot reach a local server; use a preview deployment that is open to the internet, or check after release.
- **Share the link for real** in the two or three apps the audience uses. Validators differ from what the apps draw.
- **Check a deep page as well as the home page,** since per-page tags are where mistakes hide.
- **Allow the crawlers through.** A firewall, bot protection, or `robots.txt` rule that blocks them blocks the preview. Their user agents include `facebookexternalhit`, `Twitterbot`, `Slackbot-LinkExpanding`, `LinkedInBot`, `Discordbot`, `TelegramBot`, and `WhatsApp`; Signal also identifies itself as WhatsApp.
- **Answer fast.** Discord allows ten seconds for the whole fetch, and Meta asks for a response within a few seconds. A generated image should be cached, not drawn on every request.
- **Version the image URL when the image changes,** because several apps keep the old file for as long as the URL is the same.
- **Expect old messages to keep the old preview.** A refresh affects new shares, not ones already sent.

### When Auditing

- A preview reported as broken that is only cached: the tags are right and the app has an older copy
- Tags that differ between what a browser shows and what a plain fetch returns
- A preview that works on the home page and fails on inner pages
- The page or image blocked for crawler user agents, or behind deployment protection
- A generated image that takes seconds to respond, or times out when cold
- An image replaced under the same URL, still showing the old one

### Why This Matters

Caching makes previews hard to debug: a correct fix looks like a failed one for half an hour, or a week. Knowing how each app refreshes saves chasing a problem that is already solved.

### Alternatives

A team that ships often can add an automated check that fetches key pages and asserts the tags and the image response, instead of sharing links by hand. Third-party preview checkers are a quick first look, but they imitate the apps and can be wrong.
