---
name: setup-tool-pack
description: >
  Creates a Scalekit tool pack (a virtual MCP server holding chosen
  connector tools) through the Scalekit MCP server, adds it to this
  coding agent, and hands over a starter prompt.
  Use when the user pastes a tool pack from scalekit.com/tool-packs,
  or asks to set up a tool pack or a virtual MCP server for this agent.
  It does not call tools from app code (that's `integrate-agentkit`)
  or expose AgentKit from an SDK (that's `expose-agentkit-mcp`).
---

# Set up a tool pack

Turn the pack the user pasted into a working MCP server in this agent: pick a DEV environment, ready one connection per connector, create the pack, mint a key, add it here, and walk the user through the first task. Then stop.

The pack arrives as **Inputs**: a use case and a tool list per connector. Use exactly those tools.

## How to run it

Run it as a **wizard** in the chat: you lead, the user follows, one stage at a time. Open every reply with `Stage N of 8: <name>`.

- **Agent stages** run quietly: one short line per call, then the next stage.
- **Human stages** give the user one task: the exact URL, the exact click path, and the word to type back (`continue`). Then wait. For a step in the Scalekit dashboard, find the click path with `search_docs` and give it. If the docs have none, give the URL and the usual steps: sign in, pick the environment, and open the setting by its name.
- **One agent:** you are the user's agent. Work out which one from your environment, and give only your own commands, menus and file names; other agents stay unmentioned. When no case below names you, give the general step.
- **Separate terminal:** this terminal is running you, so every command the user runs goes in a **separate terminal**. Each time, say "Open a new terminal window and run:", give the exact command in its own code block, and wait for `continue`. Commands you run yourself stay here.
- **Stop rule:** when a call fails, show the exact error, explain it in plain words, and stop at that stage.
- **DEV guard:** every create, update and mint happens in the DEV environment chosen in Stage 1. Re-check the environmentId before each one. A PRD environment is out of bounds even when the user asks; explain why and ask for a DEV one.
- Use only the IDs, names and results that tools return.
- When the user asks how something works, link the matching page from **Learn more**.

## Tools you use

Use exactly these Scalekit MCP tools:

- Environments: `list_environments`
- Catalog, read-only: `search_connectors` and `get_connector` (always `includeSetupStatus=false`), `search_tools`
- Connections: `list_agentkit_connections`, `get_agentkit_connection`, `create_agentkit_connection`, `update_agentkit_connection`
- Tool pack: `list_virtual_mcp_servers`, `get_virtual_mcp_server`, `create_virtual_mcp_server`, `create_mcp_session_token`
- Docs: `search_docs`, or read a `docs://` resource, when the user asks how something works

## Stage 1: Account, sign-in and a DEV environment

Call `list_environments` and follow the page token to the end.

- **The Scalekit tools ask for sign-in** (human stage): MCP sign-in only signs in to an existing account, so ask first whether they have a Scalekit account.
  - No: send them to https://app.scalekit.com to sign up free, and to finish onboarding until the dashboard shows. That creates their Dev environment.
  - Then, or if yes: open your MCP server list (`/mcp` in Claude Code, `/mcps` in Grok), select `scalekit`, and choose Authenticate (`i` in Grok). A browser tab opens at auth.scalekit.com; they sign in. Type `continue`.
- **The Scalekit tools are missing** (human stage): the scalekit MCP server isn't loaded here. Add it to this agent, then stop:
  - Installed but not loaded: the user restarts the agent or reloads its plugins, then pastes the prompt again.
  - You are Cursor: Settings → Plugins → turn on scalekit-agentkit, then Developer: Reload Window.
  - You are Codex: enable agentkit in `/plugins`; in a separate terminal, run `codex mcp add scalekit --url https://mcp.scalekit.com/`; then restart Codex.
  - You are Claude Code or Copilot CLI with nothing installed: in a separate terminal, run `npx -y @scalekit-inc/cli setup` and choose this agent when it asks; then restart.
  - Any other agent (Grok and the rest): add `https://mcp.scalekit.com/` as a remote HTTP MCP server named `scalekit`, the way this agent adds one, from [references/clients.md](references/clients.md). Run the command yourself when you can, show the user what you added, then have them sign in as above.
- **No environments** (human stage): onboarding isn't finished. Welcome them to AgentKit in one sentence, send them to https://app.scalekit.com to finish onboarding (that creates the Dev environment), and wait for `continue`. Still none after that: their MCP sign-in points to another workspace. Have them clear authentication for `scalekit` in `/mcp`, sign in to the workspace they just onboarded, and type `continue`.
- **Environments, none of type DEV** (human stage): send them to create one at https://app.scalekit.com (dashboard step).
- **One DEV environment:** use it and name it. **Several:** list the names and ask.

**Done when:** one DEV environmentId is chosen and named to the user.

## Stage 2: Resolve each connector

For each connector in Inputs, call `search_connectors` with its name. When several match (for example `GRANOLA` and `GRANOLAMCP`), pick by: `scalekit_credentials: available` first, then `mcp: true`, then the closest name. Say the pick and why in one line. Call `get_connector` on it and keep `scalekit_credentials` and `mcp`.

**Done when:** every connector in Inputs has one connector ID with both values recorded.

## Stage 3: Ready one connection per connector

Connections created over MCP are per user: each user signs in to the app with their own account. Name each connection `<connector ID, lower case>-toolpack`.

1. `list_agentkit_connections` with `connector` and `query` set to that name, paging to the end. Exact name on this connector: reuse it. Exact name on another connector: stop and tell the user. Not found: `create_agentkit_connection`.
2. `get_agentkit_connection`, then read `use_scalekit_creds`:
   - `true`: ready.
   - `false` and the connector has `scalekit_credentials: available`: `update_agentkit_connection` with `useScalekitCreds=true`, then confirm with `get_agentkit_connection`.
   - `false` and not available (human stage): this connector needs the user's own OAuth app. Link https://docs.scalekit.com/agentkit/connections/ and offer to set the client ID and secret. Ask for the secret only after they say yes.
   - A reused connection with its own OAuth client: leave it and say so.

**Done when:** every connector has a ready connection, or the user knows what it needs.

## Stage 4: Check the tools

For each connector, `search_tools` with `connectors=[<connector ID>]` and `summary=true`. Confirm every Inputs tool exists. For a missing one, show the closest names and ask.

**Done when:** every Inputs tool is confirmed or replaced by the user's choice.

## Stage 5: Confirm and create the pack

Name: a lowercase slug of the use case plus `-toolpack`, letters, digits and hyphens, at most 60 characters.

**Confirm gate:** show the environment, each connection, the tool count and the pack name in a short table, and ask `Create it? (yes / no)`. Wait for yes.

Then `list_virtual_mcp_servers` with the name. Same connections, tools and DIRECT exposure: reuse it. Different contents: use the name with `-2`, `-3`. Otherwise `create_virtual_mcp_server` with the name, the use case as description, one connections item per Stage 3 connection carrying exactly its Inputs tools, and `toolExposure: DIRECT`. DIRECT is fixed for packs.

**Done when:** the server ID and `mcp_server_url` are reported.

## Stage 6: Mint the key

`create_mcp_session_token` with the server ID and `accessLevel=FULL`. It belongs to this user and lasts 6 hours. The user's apps get authorized inside the new session, so nothing is approved yet.

If the mint fails because a connection has no connected account or an account isn't active (human stage): the hosted connected-accounts widget is off for this environment. Send them to turn it on at https://app.scalekit.com (dashboard step), or to their Scalekit admin, then type `continue` to mint again. That's the only fix to offer.

The token is a secret. It appears once, inside the Stage 7 snippet.

**Done when:** a token and its `expires_at` are in hand.

## Stage 7: Create the pack folder and add the pack

In the current directory, create a new folder named after the pack: `./<pack name>/`. This is the **pack folder**. The demo runs there: the pack is added for it, its files go in it, and the user starts the agent in it. When the folder already exists, reuse it. A chat app with no file access (Claude Desktop, claude.ai) has no pack folder: skip it there and in Stage 8.

Work out the client from your own environment; ask only if you can't tell. Take the one matching snippet from [references/clients.md](references/clients.md), filled with the pack name, the real URL and the real token. For Claude Code and Grok, run the command yourself from inside the pack folder, so the pack loads there. For other clients, offer to write the config, or hand the snippet over as a human stage.

Tell them the key expires at `expires_at`, and that running this skill again with the same pack reuses everything and only mints a new key.

**Done when:** the pack folder exists, the pack is added for it, and the user has the expiry time.

## Stage 8: First task

Write one starter prompt, 2 to 4 sentences, in its own code block. It fits the use case, uses only the Inputs tools, says what to do with the results, and carries this instruction word for word:

"If a tool says my account isn't connected, call connect_account for that one connection only, show me the link right away, and wait for me to say I've authorized before you retry that tool. Authorization links expire quickly, so never create links for more than one connection at a time. If I say a link expired, call connect_account again for a fresh one."

Save it in the pack folder as `AGENTS.md`: the use case, the tools per connector, the starter prompt and the instruction above. In Claude Code, also add a `CLAUDE.md` holding the line `@AGENTS.md`. Leave the token out of these files.

Show the wizard summary: environment, connections (reused or created), pack name and URL, pack folder path, tool count, key expiry. Leave the token out.

Human stage, the last one: walk the user through the first run in three numbered steps.

1. Open a separate terminal window, `cd` into the pack folder (give the full path), and start this agent there with its own command. Paste the starter prompt.
2. When a tool asks for an app, open the link and approve it. Each app asks once.
3. The first result comes back from their own tools. That is a working pack.

End with the Learn more links.

**Done when:** `AGENTS.md` is in the pack folder, and the summary, the starter prompt and the three first-run steps are shown. Stop.

## Learn more

- How AgentKit works: https://docs.scalekit.com/agentkit/concepts/
- Connections: https://docs.scalekit.com/agentkit/connections/
- Connected accounts: https://docs.scalekit.com/agentkit/connected-accounts/
- Virtual MCP servers: https://docs.scalekit.com/agentkit/mcp/overview/
- Session tokens: https://docs.scalekit.com/agentkit/mcp/session-tokens/
- Troubleshooting: https://docs.scalekit.com/agentkit/troubleshooting/

## Live lookups

- Docs index: https://docs.scalekit.com/llms.txt (full text: https://docs.scalekit.com/llms-full.txt)
- Scalekit MCP: https://mcp.scalekit.com
- CLI: `npx -y @scalekit-inc/cli --help`, https://docs.scalekit.com/dev-kit/cli/
