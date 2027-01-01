# shipkey for coding agents

A plugin that lets your coding agent (Claude Code, Codex, Cursor, Gemini CLI, or anything that can run a Node
script) use **your own** [shipkey deployment](https://github.com/chekusu/shipkey/blob/main/docs/gateway.md) instead of
holding your API keys:

- **Ask for a grant.** The agent asks your issuer and shows you a check code, an approval link and a QR code.
- **Approve on your phone.** The link opens the [shipkey app](https://github.com/chekusu/shipkey-ios) when your
  issuer names it (or your issuer's approval page); you approve with your passkey.
- **Call models through your gateway.** The agent runs its commands with the SDKs pointed at your gateway and a
  token that lasts hours. The real keys never enter its sandbox.
- **Deploy approvals.** When a deploy prints "Waiting for a passkey approval", the agent hands you the link, waits
  for your decision and does not look for a way around it.
- **Reasons and capabilities.** Every request says why (`--why`); what only some tasks need (sending mail, writing
  DNS) is a capability, asked for with `need` and approved on its own.
- **Cloud environments.** `cloud-setup` prints what to add to a platform's setup (Claude Code on the web, Codex cloud,
  Cursor cloud agents, the Copilot coding agent): the script pinned by commit and sha256, the variables, where the
  environment key goes, the hosts to allow, and the note the agent reads at start.
- **Get the app, pair it, set up or check the gateway**: `/shipkey:app`, `/shipkey:pair`, `/shipkey:gateway`.
- **An MCP server.** The plugin declares your issuer's MCP server (`<issuer>/mcp`): the same requests as tools, for
  hosts and apps that call tools rather than run a script ("MCP server" below). It never hands out a credential.

The plugin knows no deployment. You tell the agent your issuer's address once; everything else it reads from the
issuer itself.

## Install

| Host | Install |
| --- | --- |
| Claude Code | `/plugin install shipkey --marketplace chekusu/shipkey-agent-plugin` (2.1.275 or later), or `/plugin marketplace add chekusu/shipkey-agent-plugin`, then `/plugin install shipkey@shipkey` |
| Codex | `codex plugin marketplace add chekusu/shipkey-agent-plugin`, then `codex plugin add shipkey@shipkey` |
| Cursor | Copy `plugins/shipkey` to `~/.cursor/plugins/local/` |
| Gemini CLI | `gemini extensions install https://github.com/chekusu/shipkey-agent-plugin` |
| Anything else | Give the agent [`skills/shipkey/SKILL.md`](skills/shipkey/SKILL.md); it runs the script next to it |

Then say "set up shipkey with my issuer at https://…", or in Claude Code run `/shipkey:gateway https://<issuer>`.

| Command (Claude Code) | |
| --- | --- |
| `/shipkey:keys` | A live grant for this session; the approval link when you have to approve |
| `/shipkey:approve-link <link, code or log line>` | A link and QR code that open the app |
| `/shipkey:app` | How to get the phone app, and whether your issuer's links open in it |
| `/shipkey:pair` | The link and QR code that pair the app with your issuer, so requests arrive as notifications |
| `/shipkey:gateway [issuer] [gateway]` | Set up or check the issuer and gateway |
| `/shipkey:need <capability> <why>` | A capability the grant leaves out, with the reason the owner reads first |
| `/shipkey:cloud-setup [platform]` | What to add to a cloud environment's setup (claude, codex, cursor, copilot, generic) |

## The script

[`skills/shipkey/shipkey-agent.mjs`](skills/shipkey/shipkey-agent.mjs) needs Node 18 or later and nothing else. You
can run it yourself:

```bash
node shipkey-agent.mjs setup --issuer https://issuer.example.com     # finds the gateway when the issuer names it
node shipkey-agent.mjs ensure --why "nightly eval run"                # check code, link, QR code; exit 2 while it waits
node shipkey-agent.mjs wait --timeout 86400                           # in the background: it ends when you decided, so the agent goes on
node shipkey-agent.mjs exec -- npm test                               # OPENAI_BASE_URL, OPENAI_API_KEY, … for this command
node shipkey-agent.mjs link "Waiting for a passkey approval: https://issuer.example.com/deploy#ca-…"
node shipkey-agent.mjs pool list                                      # key pools, from the deployment's provisioner
node shipkey-agent.mjs pool add --pool openai-test --provider openai --origin test --id gift-1 --secret OPENAI_GIFT_1 --kind credit
node shipkey-agent.mjs pool wait                                      # until the owner approved the change with a passkey
node shipkey-agent.mjs why "re-running the failed eval"               # adds the reason to what waits
node shipkey-agent.mjs need mail.send --why "send the release notes"  # a capability, approved on its own
node shipkey-agent.mjs exec --cap mail.send -- ./send.sh
node shipkey-agent.mjs cloud-setup --platform codex                   # setup script, variables, secret, hosts
node shipkey-agent.mjs mcp --host codex                               # the issuer's MCP server, for a host's settings
```

| Setting | |
| --- | --- |
| `SHIPKEY_ISSUER`, `SHIPKEY_GATEWAY` | The deployment, instead of `setup` (for containers that start from nothing) |
| `SHIPKEY_PROVISIONER` | The provisioner that keeps key pools, when the issuer does not name it (`setup --provisioner`) |
| `SHIPKEY_ENV`, `SHIPKEY_PROFILE` | The environment's name on the approval page; a profile of the manifest |
| `SHIPKEY_ENV_KEY` | The environment key the owner got at approval: a new container renews with it without asking |
| `SHIPKEY_ENV_KEY_FILE` | A file that holds it, for platforms whose secrets exist only while the setup script runs |
| `SHIPKEY_WHY`, `SHIPKEY_CAPABILITIES` | A default reason for requests; standing capabilities to have ticked on the approval page |
| `SHIPKEY_ENROLL_CODE` | An enrolment code the owner made for a new environment |
| `SHIPKEY_APP_URL` | Where your people install the app (a TestFlight link, say), shown by `app` |
| `SHIPKEY_AGENT_HOME` | Where the grant is kept (default `~/.shipkey/agent`, readable by you only) |

What it keeps from the agent's eyes: tokens are stored with mode 600 and printed only by `env --export`; `status`,
`gateway` and `env` show names and addresses. `exec` and `env --write` are how a command gets them.

## A self-hosted node

A [shipkey node](https://github.com/chekusu/shipkey/tree/main/packages/node) runs the issuer and the gateway on the
owner's own machine, reachable only inside their Tailscale tailnet. `setup --issuer https://<node>` recognises one
(`"kind": "node"` in its `shipkey.json`) and takes its gateway (`https://<node>/gateway`) from it. The machine the agent
runs on must be on the tailnet: `cloud-setup` adds a first step that joins it with an ephemeral auth key tagged
`tag:shipkey-agent` (tailscaled in userspace, its local proxy for tailnet traffic). Joining grants nothing: every
grant still waits for the owner's passkey.

## MCP server

Every shipkey issuer answers MCP at `<issuer>/mcp` (Streamable HTTP): `get_deployment`, `request_grant`,
`wait_for_approval`, `add_reason`, `list_capabilities`, `request_capability`, `get_status` and `check_deploy`. They
ask, explain and wait; they never return a token or a key and approve nothing: every request waits for your passkey
with its check code, as from the script. The credentials still reach an environment through its environment key and
the script (`ensure`, `exec`) where its commands run. Details: [the issuer's README, MCP](https://github.com/chekusu/shipkey/blob/main/packages/issuer/README.md#mcp).

The plugin declares the server for each host. Until you name your issuer it is the **demo issuer**
(`https://demo.shipkey.dev/mcp`), whose made-up requests read as approved after 15 seconds and which issues nothing,
so the tools can be tried without a deployment. To use yours:

| Host | |
| --- | --- |
| Claude Code | Set `SHIPKEY_ISSUER` in the environment Claude Code starts in, e.g. `env` in `settings.json`; the plugin's `.mcp.json` follows it. It never sends the environment key (its fallback is the demo issuer): on the web the issuer host's network secret adds it, elsewhere `node shipkey-agent.mjs mcp --host claude` prints a server of your own, pinned to your issuer, that sends it |
| Codex, Cursor, Gemini CLI, ChatGPT | Add a server named for your issuer in the host's own settings: `node shipkey-agent.mjs mcp --host codex` (or `cursor`, `gemini`, `chatgpt`) prints it for the issuer you set up |

The environment key tells the server which environment asks (`x-cloud-env-key`, or a bearer token where the host can
only send that); without it the caller is a new environment that can ask for a grant and nothing else.

## Links and the app

An approval link is `https://<issuer>[/base]#<check code>` for a grant and `https://<issuer>[/base]/deploy#<id>` for
a deploy; `https://<issuer>[/base]/pair` pairs the app with the issuer. The script reads links with the same rules as the app, so what it prints is what the app opens. On an
iPhone the link opens the app when the issuer's domain names that build of the app (`APPLE_APP_IDS` on the issuer);
otherwise it opens the issuer's page, and the app can still scan or paste it.

## Tests

`bun test plugins` runs the script as its own process against this repository's issuer and gateway, with a software
passkey as the owner: setup, asking, the link and QR code, waiting, approval, the gateway swap, renewal, the
environment key, rejection, deploy approvals, pairing and the app. The QR encoder is checked module by module against a
reference encoder.
