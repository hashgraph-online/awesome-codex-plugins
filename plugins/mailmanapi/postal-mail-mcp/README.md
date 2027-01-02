# postal-mail-mcp

Let an AI agent mail a physical letter: no signup, no account, no API key. How an agent does it, with a whole example:
https://mailmanapi.com/guides/ai-agent-send-letter-no-account

In [Claude](https://mailmanapi.com/go/claude-guide) and [ChatGPT](https://mailmanapi.com/go/chatgpt-guide), add it from the directory, with
nothing to paste. Testing is free: one call makes a test key, and nothing is printed or charged.

The agent writes a prefilled URL with the letter and both addresses in it, or calls this MCP server and gets a payment link
back. A person checks the pages and pays by card at checkout, and [MailmanAPI](https://mailmanapi.com) prints the letter and
mails it by USPS.

One page is $1.49 by First-Class, $9.80 by USPS Certified Mail, postage included. With the return receipt it's
$13.16 as USPS's PDF of the signature, or $16.04 with the paper green card. Restricted Delivery, where only the person named
may sign, is there too. The person can cancel for 30 minutes after paying.

## Mail one letter with only a link

An agent that can only open web pages needs no POST request and nothing installed. ChatGPT, Claude or any other assistant can
write this link; put your letter and addresses in it and give it to the person who pays:

```text
https://mailmanapi.com/send?ref=ai-link#to_name=R.%20Okafor&to_line1=700%20Poplar%20St&to_city=Macon&to_state=GA&to_zip=31201&from_name=Sam%20Rivera&from_line1=206%20Washington%20St%20SW&from_city=Atlanta&from_state=GA&from_zip=30334&letter=Dear%20R.%20Okafor%2C%0A%0AI%20moved%20out%20of%2012%20Elm%20Court%20on%20November%2030.%20Please%20return%20my%20%241%2C450%20deposit%20within%2014%20days.%0A%0ASincerely%2C%0ASam%20Rivera
```

The form asks how to send it. If the person already said so, add `service=first_class`, `service=certified` or
`service=certified_err` (Certified Mail with the return receipt as a PDF) to the part after the `#`. Percent-encode every value.
The form shows the exact price, and nothing is mailed or charged before the person pays. It fills in when a person opens the
link in a browser. An assistant that opens it sees an empty form, because only a browser reads the part after the `#`.

Have a list? With the server below connected, give your agent a spreadsheet and one letter. It makes a letter for each
person, with their own name, amount or date in it, or sends everyone the same finished PDF. One link covers all of them, up to
500. You read them there and pay once. From 25 letters in one order, First-Class is $1.25 each. Without an agent, the same works at [mailmanapi.com/letters/list](https://mailmanapi.com/letters/list).

To let your agent do it every time, this is also a Claude Code and Codex plugin, an MCP server and an agent skill for
letters, Certified Mail and postcards. The agent writes it, you check every page and the price, and you pay by card. An
agent you gave a wallet, such as Stripe's Link, can mail a letter and pay for it itself in one call:
[how an AI pays](https://mailmanapi.com/llms.txt). See [Add it to your agent](#add-it-to-your-agent).

## Add it to your agent

**Claude Code plugin**, with skills for letters, Certified Mail and PDFs. It uses our hosted server, so nothing runs on
your computer:

```text
/plugin marketplace add mailmanapi/postal-mail-mcp
/plugin install mailmanapi@mailmanapi
```

**Claude Code, only the MCP server**

```sh
claude mcp add --transport http mailmanapi https://mailmanapi.com/mcp
```

**Codex plugin**, the skill and our hosted server:

```sh
codex plugin marketplace add mailmanapi/postal-mail-mcp
codex plugin add mailmanapi@mailmanapi
```

**Codex, only the MCP server**

```sh
codex mcp add mailmanapi --url https://mailmanapi.com/mcp
```

`codex exec` can't ask you, so it refuses to make a draft. To allow drafts there, add this to `~/.codex/config.toml`. A draft is
free, and nothing is mailed until somebody approves it:

```toml
[mcp_servers.mailmanapi.tools.send_mail]
approval_mode = "approve"
```

**Gemini CLI**

```sh
gemini extensions install https://github.com/mailmanapi/postal-mail-mcp
```

**Claude Desktop, Cursor, Windsurf and other apps with a JSON config**

```json
{
  "mcpServers": {
    "mailmanapi": { "command": "npx", "args": ["-y", "postal-mail-mcp"] }
  }
}
```

**VS Code** (`.vscode/mcp.json`)

```json
{
  "servers": {
    "mailmanapi": { "command": "npx", "args": ["-y", "postal-mail-mcp"] }
  }
}
```

Does your app take a web address for an MCP server? Then you don't need this package. Use `https://mailmanapi.com/mcp`.
For the Claude and ChatGPT apps, follow the steps at [mailmanapi.com/assistants](https://mailmanapi.com/assistants).

## Try it first

[postal-mail-mcp on Glama](https://glama.ai/mcp/servers/mailmanapi/postal-mail-mcp) lists every tool and its checks, and you
can test the server there with the [MCP Inspector](https://glama.ai/mcp/inspector) before you install it.

## Then ask

- "Mail a letter to my landlord by Certified Mail and ask for my deposit back."
- "What does it cost to send two pages by Certified Mail with a return receipt?"
- "Where is the letter I sent on Monday?"

Your agent gives you a private link to a hosted checkout page. Open it to check the pages and pay. Nothing is printed or charged
before that.

## Skill for other agents

Plain text, for an agent that reads web pages: https://raw.githubusercontent.com/mailmanapi/postal-mail-mcp/main/skills/send-postal-mail/SKILL.md

```sh
npx skills add mailmanapi/postal-mail-mcp
```

[`skills/send-postal-mail/SKILL.md`](skills/send-postal-mail/SKILL.md) tells any agent that reads skills how to mail a
letter from start to finish: what to ask, which service fits, and when a Post Office counter is the better choice.

## Tools

| Tool | What it does |
| --- | --- |
| `send_mail` | Prepares a letter or postcard, free, and returns the link where you check it and pay |
| `draft_letters` | Makes one letter for each row of a list, from one text with {blanks} or one finished PDF, and one link for all of them |
| `change_letters` | Changes letters you haven't paid for yet: somebody left out, an amount or a date corrected |
| `draft_contractor_notice` | Fills in a Florida Notice to Owner or a California 20-day preliminary notice from the facts of the job |
| `quote_mail` | Gives the exact price |
| `get_mail` | Says where a letter is, with its tracking number |
| `cancel_mail` | Deletes a draft, or stops a paid letter within 30 minutes |
| `verify_address` | Checks a US address |
| `bundle_approvals` | Puts drafts you already have behind one link, so you pay once |
| `list_mail_types` | Lists what you can send and the starting prices |
| `list_mail` | With an API key: lists what you have sent |
| `get_balance` | With an API key: shows your prepaid balance |
| `approve_mail` | With an API key: pays from that balance, if you turned that on |
| `approve_order` | With an API key: pays for a whole order from that balance at once, with one receipt |

It mails to addresses in the United States.

## With an API key

You don't need one to mail a letter that a person pays for. A key is for test letters and for paying from a prepaid balance. Set
`MAILMANAPI_KEY` in the server's environment. Get one at [mailmanapi.com/developers](https://mailmanapi.com/developers).
A test key goes through every step, and nothing is mailed or charged.

Building in Node or Python instead? See [mailmanapi-js](https://github.com/mailmanapi/mailmanapi-js) and
[mailmanapi-python](https://github.com/mailmanapi/mailmanapi-python).

## License

MIT. Questions: support@mailmanapi.com
