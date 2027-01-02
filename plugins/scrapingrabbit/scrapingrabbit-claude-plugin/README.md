# ScrapingRabbit plugin for Claude Code

Gives Claude real public web data through the [ScrapingRabbit](https://scrapingrabbit.com) API: YouTube, TikTok and X video transcripts, YouTube comments, tags and channels, Instagram, TikTok, Snapchat, Facebook and LinkedIn profiles, username checks, Facebook and LinkedIn ad libraries, Facebook Marketplace, LinkedIn jobs, Amazon and Walmart products and keywords, App Store apps and reviews, Google News, Maps businesses, Trends and autocomplete, domain age, authority and traffic, email verification, plus Spotify, SoundCloud, Pinterest, Twitch, Bluesky, Telegram, Airbnb, Yahoo Finance, GitHub and research papers: 190+ endpoints in all.

It adds the [ScrapingRabbit MCP server](https://github.com/scrapingrabbit/scrapingrabbit-mcp) (one read-only tool per endpoint; the plugin starts one exact, published version of it, so new endpoints arrive with plugin updates) and a short skill that tells Claude when to use the tools and how to handle costs and errors.

## Install

```
/plugin marketplace add scrapingrabbit/scrapingrabbit-claude-plugin
/plugin install scrapingrabbit@scrapingrabbit
```

Or in one line (Claude Code 2.1.275 or later): `/plugin install scrapingrabbit --marketplace scrapingrabbit/scrapingrabbit-claude-plugin`

Claude Code asks for your API key when you enable the plugin and keeps it in secure storage. Create a key at [scrapingrabbit.com/login](https://scrapingrabbit.com/login): new accounts get 1,000 free credits, no card needed. The server runs locally with `npx`, so Node.js 18 or newer is required.

To get new endpoints later, update the plugin in your terminal: `claude plugin marketplace update scrapingrabbit`, then `claude plugin update scrapingrabbit@scrapingrabbit`.

### Codex

The repo also carries a Codex manifest (`.codex-plugin/plugin.json`) with the same skill and server (`mcp.json`). Codex passes your key to the server from the environment, so set it before starting Codex:

```
export SCRAPINGRABBIT_API_KEY=sr_live_...
```

## Use

Ask in plain words, for example:

- "Summarise https://www.youtube.com/watch?v=dQw4w9WgXcQ and what the comments say about it."
- "Compare the TikTok profiles of @nasa and @spacex."
- "What do Amazon shoppers search for when they type 'standing desk'?"
- "How much traffic does example.com get, and how old is the domain?"

You pay only for successful calls. Failed calls are free, and so is a 404 (not found). A successful call with an empty result, such as a profile without posts, is charged like any other. See [scrapingrabbit.com/pricing](https://scrapingrabbit.com/pricing) for credits per call. Ask "how many ScrapingRabbit credits do I have?" to check your balance (free).

## Privacy

The plugin sends only the inputs you ask about (links, usernames, domains, search terms) and your API key to `api.scrapingrabbit.com`. See the [privacy policy](https://scrapingrabbit.com/legal/privacy) and [terms](https://scrapingrabbit.com/legal/terms).

## Help

Questions and bug reports: hello@scrapingrabbit.com, or an issue in this repository. For security reports see [SECURITY.md](SECURITY.md).

## Also available

[MCP server for other clients](https://github.com/scrapingrabbit/scrapingrabbit-mcp) · [Research workflows](https://github.com/scrapingrabbit/scrapingrabbit-skills) · [Python](https://github.com/scrapingrabbit/scrapingrabbit-python) and [Node.js](https://github.com/scrapingrabbit/scrapingrabbit-node) clients · [API docs](https://scrapingrabbit.com/docs)

## Develop

The server version is pinned in `.claude-plugin/plugin.json` and `mcp.json`. A daily workflow opens a pull request (or an issue that links the branch, if Actions may not open pull requests here) when npm has a newer one. By hand: `node scripts/bump-mcp.mjs <version>`, then `node --test scripts/*.test.mjs`. A new pin always needs a new plugin version, or installed plugins do not update.

## License

MIT
