# AskPull plugin for Claude Code, Codex and Cursor

[简体中文](README.zh-CN.md)

Ask Doubao, DeepSeek, Yuanbao, Qwen, ChatGPT, Gemini, Perplexity, Google AI Overviews and other AI platforms from your coding agent. You get the answers their users see, the pages they cite, what they searched for and how often a brand comes up.

The plugin adds the [AskPull MCP server](https://askpull.app/en/mcp) and four skills:

| Skill | Ask for example |
| --- | --- |
| `check-ai-visibility` | Does AI recommend our CRM? Compare us with two competitors. |
| `get-ai-answers` | Ask Doubao and DeepSeek this question and show their sources. |
| `ai-search-queries` | What did ChatGPT search for before it answered? |
| `build-with-askpull` | Build a weekly tracker for these ten questions. |

## Install

**Claude Code**

```
/plugin marketplace add askpull/askpull-plugin
/plugin install askpull@askpull
```

Then run `/mcp`, choose askpull and sign in.

**Codex**

```bash
codex plugin marketplace add askpull/askpull-plugin
codex plugin add askpull@askpull
codex mcp login askpull
```

**Cursor**

```bash
git clone https://github.com/askpull/askpull-plugin ~/.cursor/plugins/local/askpull
```

Then run **Developer: Reload Window** and sign in when Cursor asks.

Signing in opens AskPull in the browser, where you pick a key or create one with a spending cap. New accounts get $0.20 of trial credit, with a daily limit shared by all trial accounts.

## What it costs

You pay per answer, at the [prices listed here](https://askpull.app/en/pricing). There is no subscription. Quotes, reports and reading saved answers are free, and so are failed captures. The skills tell the agent to show you the price and wait for your yes. The spending cap on your key is the hard limit.

## What is sent

Your questions go to AskPull and from there to the platforms you choose. Brand names you enter for a report go to AskPull only. The plugin itself contains no code and sends nothing on its own. See the [privacy policy](https://askpull.app/en/privacy).

## Links

- [Documentation](https://askpull.app/en/docs)
- [Clients and examples](https://github.com/askpull/askpull)
- support@askpull.app

AskPull is not affiliated with the AI platforms or editors named here. The plugin is under the [MIT license](LICENSE). Using the service is covered by the [Terms of Service](https://askpull.app/en/terms).
