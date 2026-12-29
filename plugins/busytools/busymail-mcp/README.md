# Busymail MCP shim

A small stdio MCP server that connects an MCP client to Busymail. It forwards every request to Busymail's hosted MCP endpoint, and it moves files between your disk and your mail without their bytes passing through the model.

## Why this exists

An AI client has a limit on how much text it can carry in one message. Base64 of a real attachment is 4/3 of the file, so a client talking straight to the endpoint cannot attach or save a large file: the file would have to pass through the conversation. This shim is the piece that runs on your machine instead. It reads a file from disk and sends its bytes to Busymail, and it saves an attachment from Busymail straight to disk, in both cases without the bytes entering the conversation.

It is a proxy, not a second copy of the API. It knows the name `send_email` and nothing else about the tool list, and it forwards everything it has never heard of unchanged.

## Requirements

- Node.js 18 or later (it uses the built-in `fetch`).
- A Busymail account and an MCP token. Create a token under **Settings, MCP** in Busymail.

## Install

Add this to your MCP client's server config, with your token in place of the placeholder:

```json
{
  "mcpServers": {
    "busymail": {
      "command": "sh",
      "args": ["-c", "shim=$(mktemp -d)/shim.mjs && curl -fsSL https://busymail.app/mcp-shim -o \"$shim\" && exec node \"$shim\""],
      "env": {
        "BUSYMAIL_TOKEN": "bmail_paste_your_token_here",
        "BUSYMAIL_MCP_URL": "https://busymail.app/mcp"
      }
    }
  }
}
```

The command fetches the shim into a private temporary directory on each start and runs it. `BUSYMAIL_MCP_URL` is optional and defaults to `https://busymail.app/mcp`. The one-liner assumes a POSIX shell; where your client cannot run `sh`, download `mcp-shim.mjs` and point the client at `node` with the file's path.

You can also run the file from this repository directly:

```sh
BUSYMAIL_TOKEN=bmail_your_token node mcp-shim.mjs
```

The file served at https://busymail.app/mcp-shim is the source of truth and this repository mirrors it.

Claude Code users can install the plugin instead with `/plugin marketplace add busytools/busymail-mcp`; the steps are in [.claude-plugin/README.md](.claude-plugin/README.md).

Codex users can install the plugin instead with `codex plugin marketplace add busytools/busymail-mcp`, then `codex plugin add busymail@busymail`; Codex signs in through Busymail's OAuth consent screen.

## What it does with files

**Attaching.** `send_email` takes an `attachments` array. Give an attachment a `path` instead of `content_base64` and the shim reads that file on your machine, encodes it, and forwards the call. Give both and it refuses rather than picking one. A path that is not a regular file is reported back, not retried.

**Downloading.** The shim adds one tool of its own, `download_attachment`. Give it the `attachment_id` that `get_conversation` reports and it fetches the bytes, writes them to a new private temporary directory, and returns the path. The destination is chosen on your machine, never by the model. Nothing deletes these files; remove them when you are done.

## What it does not do

- It does not send mail. `send_email` is forwarded to Busymail and the shim adds no sending behaviour of its own; what Busymail does with the call is Busymail's behaviour, under your account's rules, and the setup page documents it.
- It does not connect to IMAP, read mail, or store mail on your machine.
- It does not implement Busymail's tools. Everything it does not know is forwarded unchanged, so a tool added to Busymail after this shim ships still works.
- It does not run without a Busymail account and token.
- It does not delete the files it downloads.

## Security

- The token goes only to the endpoint you configured. Redirects are refused, so a token cannot be sent somewhere else.
- Downloads go into a new directory per file, created private to your user, and a name or id that tries to escape it is refused.
- The shim writes nothing outside that directory.

## Codex plugin manifest

Codex is OpenAI's coding agent, and it reads the repo root as an Agent Plugins 1.0.0 package: `plugin.json` plus `mcp.json`, separate from the Claude Code plugin in `.claude-plugin/`. The root `mcp.json` deliberately omits `extensions["com.openai"].auth`. Codex's Agent Plugin MCP parser rejects unknown server fields (`AgentPluginMcpServer` uses `deny_unknown_fields`), so with that block present Codex's app-server `plugin/read` method returned `mcpServers: []` and the plugin exposed no tools in Codex; the agent-plugins.org 1.0.0 `mcp.schema.json` also sets `additionalProperties: false`.

OAuth discovery does not depend on the block. An anonymous `tools/call` to https://busymail.app/mcp returns 401 with `WWW-Authenticate: Bearer resource_metadata="https://busymail.app/.well-known/oauth-protected-resource"`, and both `/.well-known/oauth-protected-resource` and `/.well-known/oauth-authorization-server` answer 200; the authorization-server document advertises the authorize, token and registration endpoints that the removed block declared.

OpenAI's public-submission docs (https://developers.openai.com/plugins/deploy/submission) still ask for `extensions["com.openai"].auth` in `mcp.json`, and for the same block in `.mcp.json` for Codex (Codex's own config file; this repo's `.mcp.json` is the Grok Build plugin server config and carries no auth block, which affects only a directory submission, not Codex loading the plugin). A ChatGPT directory submission built from this manifest needs that block added separately, or OpenAI needs to settle the conflict in openai/codex#68669.

## Links

- Setup guide: https://busymail.app/mcp-setup
- Terms: https://busymail.app/terms
- Privacy: https://busymail.app/privacy

## Licence

MIT.
