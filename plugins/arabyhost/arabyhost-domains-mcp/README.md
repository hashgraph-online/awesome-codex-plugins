# ArabyHost Domain Search: a public MCP server

Ask **Claude, ChatGPT, Cursor or any MCP client** for a domain name and get a live answer: is it available, what does it cost for a year in the buyer's own currency, and a link to order it. The same server lists web hosting, WordPress, business email and reseller plans with their prices.

- **Server address:** `https://panel.arabyhost.com/mcp/domains` (Streamable HTTP)
- **Sign-in:** none. No account and no key
- **Read only:** it searches and lists prices; it never orders or pays for anything
- **Registry name:** `com.arabyhost/domains` in the [official MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers?search=arabyhost)
- **Guide:** [Find a domain with your AI assistant](https://arabyhost.com/en/guides/search-domain-with-ai/) · [بالعربي](https://arabyhost.com/guides/search-domain-with-ai/)

Prices come back in **Egyptian pounds** for Egypt, **Saudi riyals** for Saudi Arabia and US dollars elsewhere, from the live price list of [ArabyHost](https://arabyhost.com/en/).

## Connect

### Claude Code

As a plugin, with a skill that knows how to pick a good name:

```
/plugin marketplace add arabyhost/arabyhost-domains-mcp
/plugin install arabyhost-domains@arabyhost
```

Or the server alone:

```bash
claude mcp add --transport http arabyhost-domains https://panel.arabyhost.com/mcp/domains
```

### Claude and ChatGPT

Add a custom connector with the address `https://panel.arabyhost.com/mcp/domains` and choose no authentication.

### Codex

```bash
codex mcp add arabyhost-domains --url https://panel.arabyhost.com/mcp/domains
```

### Gemini CLI

```bash
gemini extensions install https://github.com/arabyhost/arabyhost-domains-mcp
```

### Cursor

Put [examples/cursor-mcp.json](examples/cursor-mcp.json) in `~/.cursor/mcp.json`.

### VS Code

Put [examples/vscode-mcp.json](examples/vscode-mcp.json) in `.vscode/mcp.json`.

### OpenCode

```bash
opencode mcp add arabyhost-domains --global --url https://panel.arabyhost.com/mcp/domains
```

It works at once: there is nothing to sign in to. For the naming skill, copy [skills/find-a-domain](skills/find-a-domain) to `~/.config/opencode/skills/`.

### Strands Agents

[examples/strands_agent.py](examples/strands_agent.py) gives a Python agent built with [Strands Agents](https://strandsagents.com) the domain search and the price list:

```python
from strands.tools.mcp import MCPClient

domains = MCPClient(url="https://panel.arabyhost.com/mcp/domains")
```

Pass `domains` in the agent's `tools`. The whole guide: [Domain tools for AI agents, with Strands Agents](https://arabyhost.com/en/guides/domain-tools-for-ai-agents/#with-strands-agents).

## Tools

| Tool | What it answers | Input |
|---|---|---|
| `search_domain` | Is this name available, and what does it cost? Also checks the same name in other extensions, and suggests close names when it is taken. Each available name has an `order_url` | `name`, `country` |
| `domain_prices` | Price of each extension: registration, renewal and transfer | `country` |
| `check_domain_transfer` | Can a domain registered elsewhere be moved now, at what price, and what will its new expiry date be? | `domain`, `country` |
| `hosting_plans` | Hosting plans with monthly and yearly prices and what each includes | `country`, `kind` (optional: `hosting`, `wordpress`, `woocommerce`, `ai`, `email`, `reseller`) |
| `ways_to_pay` | How a buyer pays from their country, and when the service starts with each way | `country` |

`country` is the buyer's two-letter code (`EG`, `SA`, `AE`, `MA`...). It decides the currency.

## Try it

Ask your assistant:

- "Is noorstore.com available, and how much is it in Egyptian pounds?"
- "Suggest five short .com names for a coffee shop in Cairo and check which ones are free."
- "Can I move example.com from GoDaddy now, and what would it cost?"
- "Which plan is enough for one WordPress site, and can I pay with InstaPay?"

Or call it directly:

```bash
curl -s https://panel.arabyhost.com/mcp/domains \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"search_domain","arguments":{"name":"noorstore","country":"EG"}}}'
```

A Python example with no dependencies is in [examples/search.py](examples/search.py).

## What it sends

The plugin talks to one address only, `https://panel.arabyhost.com/mcp/domains`. A call carries what the tool needs: the domain name being searched, the buyer's two-letter country code and, for plans, the kind of hosting. It does not send your conversation, your files or anything that identifies you, and it needs no account. How ArabyHost handles data: [privacy policy](https://arabyhost.com/en/legal/privacy/).

## Fair use

The search asks the registry live, so please send searches people actually want an answer to. Bulk checking of name lists is limited.

To sell domains from your own site or app, use the [domain reseller API](https://arabyhost.com/en/domain-reseller/) instead. To manage a hosting account from your AI app, see [arabyhost-mcp](https://github.com/arabyhost/arabyhost-mcp).

## About ArabyHost

Arabic web hosting for Egypt and the Gulf: [domain registration](https://arabyhost.com/en/domain-registration/), [web hosting](https://arabyhost.com/en/web-hosting/), [WordPress hosting](https://arabyhost.com/en/wordpress/) and [business email](https://arabyhost.com/en/email/). In Egypt you can pay in pounds with Vodafone Cash and other wallets, InstaPay, Meeza, Visa or Mastercard.

---

## بالعربي

خادم MCP عام من **عربي هوست**، من غير حساب ولا مفتاح. اسأل Claude أو ChatGPT عن اسم دومين، ويرد عليك من جهة التسجيل على طول: متاح ولا لأ، وسعره في السنة بالجنيه المصري أو الريال أو الدولار، ولينك الحجز.

- العنوان: `https://panel.arabyhost.com/mcp/domains`
- في Claude Code:

```bash
claude mcp add --transport http arabyhost-domains https://panel.arabyhost.com/mcp/domains
```

- الشرح الكامل: [ازاي تدوّر على دومين بالذكاء الاصطناعي](https://arabyhost.com/guides/search-domain-with-ai/)

[حجز دومين](https://arabyhost.com/domain-registration/) · [أسعار الدومينات](https://arabyhost.com/domains/) · [شراء دومين بالجنيه المصري](https://arabyhost.com/guides/buy-domain-egyptian-pounds/) · [استضافة مواقع](https://arabyhost.com/web-hosting/)

## License

The documentation and examples in this repository are under the [MIT License](LICENSE).
