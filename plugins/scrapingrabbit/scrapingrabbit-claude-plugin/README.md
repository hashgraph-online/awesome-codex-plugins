# ScrapingRabbit plugin for Claude Code

Gives Claude real public web data through the [ScrapingRabbit](https://scrapingrabbit.com) API: YouTube, TikTok and X video transcripts, YouTube comments, tags and channels, Instagram, TikTok and Snapchat profiles and username checks, Amazon and Walmart products and keywords, App Store apps and reviews, Google News, Maps businesses, Trends and autocomplete, domain age, authority and traffic, email verification, plus Spotify, SoundCloud, Pinterest, Twitch, Bluesky, Telegram, Airbnb, Yahoo Finance, GitHub and research papers: 144 endpoints in all.

It adds the [ScrapingRabbit MCP server](https://github.com/scrapingrabbit/scrapingrabbit-mcp) (one read-only tool per endpoint; the plugin always starts its latest version, so new endpoints show up without a plugin update) and a short skill that tells Claude when to use the tools and how to handle costs and errors.

## Install

```
/plugin marketplace add scrapingrabbit/scrapingrabbit-claude-plugin
/plugin install scrapingrabbit@scrapingrabbit
```

Claude Code asks for your API key when you enable the plugin and keeps it in secure storage. Create a key at [scrapingrabbit.com/login](https://scrapingrabbit.com/login): new accounts get 1,000 free credits, no card needed. The server runs locally with `npx`, so Node.js 18 or newer is required.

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

Calls cost credits only when they return data (see [scrapingrabbit.com/pricing](https://scrapingrabbit.com/pricing) for credits per call); failed calls are free. Ask "how many ScrapingRabbit credits do I have?" to check your balance (free).

## Privacy

The plugin sends only the inputs you ask about (links, usernames, domains, search terms) and your API key to `api.scrapingrabbit.com`. See the [privacy policy](https://scrapingrabbit.com/legal/privacy) and [terms](https://scrapingrabbit.com/legal/terms).

## Also available

[MCP server for other clients](https://github.com/scrapingrabbit/scrapingrabbit-mcp) · [Agent skill](https://github.com/scrapingrabbit/scrapingrabbit-skills) · [Python](https://github.com/scrapingrabbit/scrapingrabbit-python) and [Node.js](https://github.com/scrapingrabbit/scrapingrabbit-node) clients · [API docs](https://scrapingrabbit.com/docs)

## License

MIT
