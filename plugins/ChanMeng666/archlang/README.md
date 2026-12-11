# ArchLang plugin

ArchLang is a text language for floor plans (`.arch` files) and a deterministic compiler that turns
them into SVG, DXF and PDF drawings and checks them. This plugin gives the agent:

- five skills (`skills/`): the `archlang` workflow and four task skills (brief to plan, edit,
  export, review). They require the `archlang` CLI installed globally (see below), or fall back to the hosted MCP tools.
- the ArchLang MCP server, the hosted one at `https://mcp.archlang.uk/mcp` (Streamable HTTP, no
  sign-in, rate-limited).

## Install

In Claude Code:

```text
/plugin marketplace add ChanMeng666/archlang
/plugin install archlang@archlang
```

or, from a shell, `claude plugin install archlang --marketplace ChanMeng666/archlang`.

## What it sends

When the agent calls one of the MCP server's tools, the plan text and the drawing options it passes
are sent to `mcp.archlang.uk`, compiled in memory and returned. The server keeps no request log and
no account. It keeps a rendered drawing in the edge cache when a tool returns an `/svg/` link (the
drawing carries the plan's labels), and aggregate request counts (method, tool name, refusal reason;
no plan text, no address) for three months. The sender's IP address is used only as a rate-limit key. The full policy:
<https://archlang.uk/privacy>.

## Installing the CLI

The CLI runs locally and sends nothing. Install it globally with npm:

```bash
npm i -g @chanmeng666/archlang
```

## Using the local MCP server

The local MCP server, `@chanmeng666/archlang-mcp`, sends nothing and also renders PNG. Install it globally:

```bash
npm i -g @chanmeng666/archlang-mcp
```

Then add it to Claude Code's MCP configuration, and disable the plugin's hosted `archlang` server in `/mcp`.

Source, issues and the security policy: <https://github.com/ChanMeng666/archlang>. MIT licence
(`LICENSE.txt`).
