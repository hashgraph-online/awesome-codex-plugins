# ValorBrain

**Shared memory for teams that work with AI agents.** What someone decides in one session reaches the next person or agent, with who said it, when, and the source.

It works for one person too: one memory for all of your agents, in every tool you use.

## Try it

- "What did we decide about the pricing page, and who decided it?"
- "We are going with Postgres 18 for the new service, because of the backup tool. Record it."
- "I'm stopping here. Hand this over to Ana, with what is left to do."

A real answer from Claude Code, over a test workspace with a made-up company, to "How much is the Pro plan, who decided it and what did we turn down?":

> **The Pro plan goes from US$ 49 to US$ 59 per month on 1 January 2027.** Today is 23 December 2026, so it's still US$ 49. Current customers keep US$ 49 until their renewal.
>
> - **Who decided:** Ana Souza (product), on 10 December 2026.
> - **Why:** storage per account doubled since June, and the plan stopped covering it.
> - **Turned down:** a cap on storage, because 3 of the 5 largest customers would hit it in the first month.

### Without an account

A read-only demo is open to any MCP client: the memory of a made-up company, with no token and no login.

```
claude mcp add --transport http --scope user valorbrain-demo https://demo.valorbrain.si/mcp
```

Open a new session and ask: "Using valorbrain-demo, can I deploy the orders service on 26 December?" The [demo page](https://valorbrain.si/demo/?utm_source=github&utm_medium=readme&utm_campaign=demo) has the command for the other clients and four more questions.

## What you get

| Skill | What it does |
|---|---|
| `recall` | Finds past decisions, facts and open work, and answers with the author, the date and the source |
| `record` | Saves a decision as a dated fact plus the reasoning, under a key that the next change reuses |
| `handoff` | Passes unfinished work to a teammate, another agent or your next session, with what is done, what is open and the next step |

The plugin also connects the ValorBrain MCP server, which holds the memory. The same workspace works from Claude, Claude Code, Codex, Cursor, Gemini CLI, VS Code and any other client that speaks MCP.

## Install

**Claude Code**

```
/plugin marketplace add ValorBrain/valorbrain-plugin
/plugin install valorbrain@valorbrain
```

Then run `/mcp`, choose `valorbrain` and sign in.

**Codex**

```
codex plugin marketplace add ValorBrain/valorbrain-plugin
codex plugin add valorbrain@valorbrain
codex mcp login valorbrain
```

**Gemini CLI**

```
gemini extensions install https://github.com/ValorBrain/valorbrain-plugin
```

Then run `/mcp auth valorbrain`.

**OpenClaw**

```
openclaw mcp add valorbrain --url "https://mcpbrain.valor.digital/mcp?profile=team" --transport streamable-http --auth oauth
openclaw mcp login valorbrain
```

This connects the server. The [docs page](https://docs.valorbrain.com.br/en/docs/integrations/openclaw) has the demo and the check.

**Hermes Agent** has a plugin of its own, a memory provider that adds what relates to each message: [hermes-valorbrain](https://github.com/ValorBrain/hermes-valorbrain).

**Kiro** and other clients that read [Agent Plugins](https://agent-plugins.org): this repository is a package in that format, with `plugin.json`, `mcp.json` and `skills/` at the root.

**Only the skills**, for an agent that already has the server:

```
npx skills add ValorBrain/valorbrain-plugin
```

**Any other MCP client**: add `https://mcpbrain.valor.digital/mcp?profile=team` as a remote server and sign in with OAuth.

The first sign-in creates the workspace. The free plan is one person with all of their agents, and needs no card. Sharing with other people is part of the [paid plans](https://valorbrain.si/pricing/).

## What leaves your machine

Only what a tool call carries: the question it searches for, or the text it saves. Each call goes to `mcpbrain.valor.digital` over HTTPS, under the account you signed in with.

The plugin has no hooks and no scripts. It does not read your files, your conversation or your environment, and it installs nothing. Everything it contains is Markdown and JSON in this repository.

Data is stored in Brazil. People in your workspace see what you save, unless you save it as private. `memory_forget` removes an entry and what was derived from it, and cannot be undone. See the [privacy policy](https://valorbrain.si/legal/privacy/).

Do you want context added to every prompt, without asking? That needs hooks, and lives in a [separate plugin](https://github.com/ValorBrain/valorbrain-harness/tree/main/claude-code) that lists what it sends.

## Help

- Documentation: https://docs.valorbrain.com.br/en/docs/mcp
- Support: https://valorbrain.si/contact/
- Something wrong in the plugin: [open an issue](https://github.com/ValorBrain/valorbrain-plugin/issues)

Made by [Valor Digital](https://valor.digital). MIT license.
