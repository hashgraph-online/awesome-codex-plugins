---
name: setup-agentkit
description: >
  Configures AgentKit so a project has a dashboard connection, env
  credentials, and a first connector path.
  Use when the user wants to setup AgentKit in this project, add
  AgentKit, or connect GitHub/Gmail/Slack.
  It does not write app-code tool calls (that's `integrate-agentkit`)
  or build a tool pack (that's `setup-tool-pack`).
---

# Setup AgentKit

Get this project to the point where its code can call AgentKit: an account, API credentials in `.env`, and the connections it needs. Then hand off and stop: `integrate-agentkit` writes app-code tool calls, and a complete example's own `AGENTS.md` takes over its run.

## How to run it

Run it as a **wizard** in the chat: you lead, the developer follows, one stage at a time. Open every reply with `Stage N of 5: <name>`.

- **Agent stages** run quietly: one short line per action, then the next stage.
- **Human stages** give the developer one task: the exact URL, the exact click path, and the word to type back (`continue`). Then wait. Take Scalekit dashboard click paths from the docs (`search_docs` on the Scalekit MCP server, or https://docs.scalekit.com/llms.txt). When the docs leave a gap, give the URL and the most likely path, say it may differ slightly, and move on.
- **Separate terminal:** this terminal is running you, so any command the developer runs goes in a **separate terminal**. Say "Open a new terminal window and run:", give the command in its own code block, and wait for `continue`.
- **Stop rule:** when something fails, show the exact error, explain it in plain words, and stop at that stage.
- **Credentials stay with the developer.** The developer pastes credential values into `.env` themselves. You write the names, point to the dashboard, and check that values arrived by counting, never by reading them. This keeps `SCALEKIT_CLIENT_SECRET` out of the chat and out of your context.
- **Dev first:** every dashboard step uses the developer's Dev environment.

## The project's own instructions

Look for an `AGENTS.md` in this folder. When it has a "How to run this example" section and a Connection Name table, it is a complete example: its env names, Connection Names and run steps are the source of truth, and this skill only walks the developer through the dashboard. Otherwise, the defaults below apply.

- **Env names:** `SCALEKIT_ENVIRONMENT_URL`, `SCALEKIT_CLIENT_ID`, `SCALEKIT_CLIENT_SECRET`. Older samples call the URL `SCALEKIT_ENV_URL`; write `SCALEKIT_ENVIRONMENT_URL`.
- **Connections:** new environments ship one, GitHub, Connection Name `github-connect`, the default when the developer names no connector. Every other connector, Gmail included, needs its own connection in the dashboard. Code uses the **Connection Name** exactly as the dashboard shows it, not the connector slug.

## Stage 1: Account and Dev environment

Human stage. Ask whether they have a Scalekit account.

- No: send them to https://app.scalekit.com to sign up free and finish onboarding until the dashboard shows. That creates their Dev environment.
- Yes: have them sign in at https://app.scalekit.com and pick their Dev environment in the environment switcher.

They type `continue`.

**Done when:** the developer has typed `continue` with the Dev environment open.

## Stage 2: Write the env names

Agent stage. Pick the env file: `.env` in this folder. When `.env` is missing and a `.env.example` exists, copy `.env.example` to `.env`. Then add each Scalekit name that is still missing:

```bash
SCALEKIT_ENVIRONMENT_URL=<paste from dashboard>
SCALEKIT_CLIENT_ID=<paste from dashboard>
SCALEKIT_CLIENT_SECRET=<paste from dashboard>
```

Make sure `.gitignore` covers `.env`.

**Done when:** all three names are in `.env`, and `git check-ignore -q .env` exits 0 (or the folder isn't a git repo).

## Stage 3: Paste the API credentials

Human stage. Tell the developer:

1. In the dashboard, open **Developers → Settings → API Credentials**.
2. Copy the **Environment URL** and **Client ID** from Environment details into `SCALEKIT_ENVIRONMENT_URL` and `SCALEKIT_CLIENT_ID` in `.env`.
3. Under **Client secrets**, click **Generate new secret**. It is shown once: paste it into `SCALEKIT_CLIENT_SECRET` straight away, and save. Lines copied from `.env.example` may hold sample values; replace those too.
4. Type `continue`.

Then check without printing any value. With a `.env.example` in the folder, count the Scalekit lines that differ from it:

```bash
diff <(grep '^SCALEKIT_' .env.example) <(grep '^SCALEKIT_' .env) | grep -c '^>'
```

Without one, count the placeholders left: `grep -c '<paste from dashboard>' .env`.

**Done when:** the first count is at least `3`, or the placeholder count is `0`, and `grep -cE '^SCALEKIT_(ENVIRONMENT_URL|CLIENT_ID|CLIENT_SECRET)=.+' .env` prints `3`. Otherwise, name the line that still needs a value and repeat this stage.

## Stage 4: Connections

List the Connection Names the project needs: the project's Connection Name table, else the connector the developer named, else `github-connect`. `github-connect` already exists in a new environment.

Human stage, one connection per reply. For each one that is missing, tell the developer:

**Scalekit dashboard → AgentKit → Connections → Add connection** → select <connector> → set **Connection Name** to `<name>` exactly → Save.

When the connector needs its own OAuth app (its page under https://docs.scalekit.com/agentkit/connectors.md says so), link that page and have them enter the client ID and secret in the dashboard form. When the dashboard already shows a row for the connector under another name, ask whether to use that name; a complete example's table wins.

They type `continue` after each.

**Done when:** every Connection Name on the list exists in the dashboard, as the developer confirmed.

## Stage 5: Hand off and stop

Agent stage. Show a short summary: the env file, the three names set (names only), and each connector with its Connection Name.

- A complete example: return to its `AGENTS.md` "How to run this example" at the step after credentials and connections.
- OpenClaw, Hermes, or an always-on host: name `integrate-agentkit-host`.
- Otherwise: name `integrate-agentkit`, which creates a connected account, an authorization link, and one `execute_tool` call.

**Done when:** the summary is shown, the next step or skill is named, and this skill has stopped.

## Reach for

- `discover-connectors` for the live tool catalog
- `integrate-agentkit-host` for OpenClaw or Hermes
- `setup-saaskit` if the developer wanted app login
- If the Scalekit plugin or CLI is missing, give the developer the install guide to follow: https://docs.scalekit.com/agentkit/coding-agents/

## Live lookups

- Docs index: https://docs.scalekit.com/llms.txt
- Connector catalog: https://docs.scalekit.com/agentkit/connectors.md
- Connections: https://docs.scalekit.com/agentkit/connections/
- Scalekit MCP server: https://mcp.scalekit.com (needs no env vars; it does not replace the SDK credentials)
