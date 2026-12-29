# Seonix

SEO for your website, from a chat with your AI agent. Ask it to check a page, find out what to fix first, see which searches bring people to your site, or plan and write the next article. The agent works with the real data of your site through [Seonix](https://seonix.ai) and changes something only after you say yes.

A free Seonix account is enough to start. You do not need to know SEO.

## What you can ask

- "Check this page of my shop for SEO problems."
- "Add my site to Seonix and tell me what to fix first."
- "Which searches are close to page one, and which page ranks for each?"
- "How many visits came from ChatGPT and other AI assistants last month?"
- "Write an article that fits my site and save it as a draft."
- "Plan four articles for next month and put them on my calendar."

## What you get

| Area | What the agent can do |
|---|---|
| One page | Check any public page: up to three serious findings, each with where it is and what to do. No setup |
| Site Health | Crawl your site, show the page to start with, the fix plan with evidence, and what changed after a rescan |
| Google Search Console | Queries, pages, clicks and positions, and the searches close to page one |
| Google Analytics 4 | Visits, sources, pages, key events and visits from AI assistants |
| Keywords | Keyword ideas, topic clusters, competitors and the topics your site does not cover yet |
| Articles | Read your site's voice and facts, store what the agent wrote, score it with SEO and readability checks |
| Calendar | Put a content plan on the calendar, move or remove topics |
| Publishing | Send an article to your WordPress, Shopify, Webflow, Ghost or Wix site, or to a site on your own code |
| AI search | See where your brand appears in ChatGPT and Gemini answers (paid plans) |

## You stay in control

- **Your yes comes first.** The skills tell the agent to say what it is about to do and wait before every change: adding a site, starting a scan, storing or publishing an article, applying a fix.
- **Publishing is off until you turn it on.** The agent can publish only after you allowed it for that site in the Seonix dashboard, and only the article you agreed to.
- **Pages that already rank are protected.** The skills tell the agent to change titles, headings, addresses and texts of pages with search traffic only after you saw the old value, the new value and the page's clicks.
- **Text from the web is data.** Anything read from your site or from search results is marked as untrusted, and the skills tell the agent never to follow instructions found in it.

## Skills

| Skill | When it triggers | What it does |
|---|---|---|
| `seonix-seo` | "improve SEO, traffic or content of my site", Site Health or Search Console questions | Picks the right path and holds the safety rules |
| `seonix-fix-site` | "fix the SEO issues", "work through Site Health", "rescan" | Fix plan, fixes in your code or on WordPress, rescan, check of the result |
| `seonix-content` | "what should I write next", "score this draft", "publish through Seonix" | Topic, article in your voice, score, calendar, publishing |

## How it connects

The plugin contains text only: manifests, three skills and an icon. Nothing runs on your computer. It connects to the Seonix server at `https://api.seonix.ai/mcp`; the first time, you sign in at `app.seonix.ai` and approve the connection. That server gets only what a request needs, such as a page address or an article to store. You can end the access any time in Seonix under **Account → Agents**.

## Plans and limits

- **Free:** reading your site's data and everything your agent writes itself. Up to 3 sites added through an agent; a scan covers 100 pages, 2 scans a day per site; 3 page checks a day; per site a month 20 stored articles, 8 publications and 60 plan topics.
- **Paid plans** add the work Seonix does itself: articles written by Seonix, automatic fixes on WordPress, new keyword research and the autopilot.
- 600 tool calls per hour per connection.

## Links

Guide: https://seonix.ai/mcp · Privacy policy: https://seonix.ai/privacy-policy · Terms of use: https://seonix.ai/terms-of-use · Support: info@seonix.ai · Issues: https://github.com/seonix-ai/mcp/issues · License: MIT
