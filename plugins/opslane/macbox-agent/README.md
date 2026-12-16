<p align="center"><img src="logo.png" width="96" alt="macbox"></p>

<h1 align="center">macbox</h1>

<p align="center"><b>A real Mac for your coding agent.</b><br>
Claude Code, Codex, Cursor, or any MCP client can build, test, run, and tap through native iOS
apps from Linux, a cloud sandbox, or WSL on Windows.</p>

<p align="center">
<a href="https://www.npmjs.com/package/macbox"><img src="https://img.shields.io/npm/v/macbox" alt="npm"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT"></a>
<a href="https://discord.gg/zukPCGsTnw"><img src="https://img.shields.io/badge/discord-join-5865F2" alt="Discord"></a>
<a href="https://glama.ai/mcp/servers/opslane/macbox-agent"><img src="https://glama.ai/mcp/servers/opslane/macbox-agent/badges/score.svg" alt="macbox MCP server on Glama" height="20"></a>
</p>

Coding agents run on Linux, and Xcode doesn't. So when an agent changes an iOS app it can't
build it, run the tests, or see whether the screen it just edited looks right. macbox sends
the project to a Mac mini running the latest Xcode and gives the agent back what it needs to
check its own work:

```
$ macbox test --only-testing TallyTests
PASS TallyTests.CounterTests testIncrementAddsOne (0.00s)
PASS TallyTests.CounterTests testIncrementUsesStep (0.00s)
PASS TallyTests.CounterTests testResetReturnsToZero (0.00s)
PASS TallyTests.CounterTests testStartsAtZero (0.00s)
macbox: test succeeded in 1m7s (billed 1 minute, 4 tests passed).

$ macbox run
macbox: watch and drive it: https://…
```

https://github.com/user-attachments/assets/f097334e-2a53-4f5b-b94d-eb5517c5d4f3

- **Build and test:** `xcodebuild` and your XCTest and UI tests. The agent gets one PASS/FAIL
  line per test and the error lines, not the whole build log.
- **Run and drive the app:** launch it in the iOS simulator, read what's on screen, tap,
  type, and swipe, so the agent can check its own work.
- **Watch live:** every running app gets a browser link where you can watch and use it too.

$0.05 per Mac minute, whole minutes only, and a job under a minute is free. New accounts get
$10 of credit at **[macbox.ai](https://macbox.ai)**.

## Set up

The quickest way: tell your agent

> Set up macbox by following https://macbox.ai/guide/

Or pick your client:

**Claude Code (plugin: skill + MCP tools)**

```sh
claude plugin marketplace add opslane/macbox-agent
claude plugin install macbox@macbox
```

**Codex (plugin: skill)**, with the macbox CLI installed (below):

```sh
codex plugin marketplace add opslane/macbox-agent
codex plugin add macbox@macbox
```

**Any MCP client** (Codex, Cursor, Claude Desktop, VS Code, ...), with Node 18+:

```json
{
  "mcpServers": {
    "macbox": { "command": "npx", "args": ["-y", "macbox", "mcp"] }
  }
}
```

**The CLI** (macOS or Linux):

```sh
curl -fsSL https://macbox.ai/install.sh | sh
macbox login
macbox setup      # installs the skill for Claude Code and Codex, and notes in CLAUDE.md / AGENTS.md
```

**Just the skill** (Claude Code, Codex, Cursor, Gemini CLI, OpenCode, and
[more](https://skills.sh)):

```sh
npx skills add opslane/macbox-agent
```

If the CLI isn't set up yet, the skill sends your agent to the guide to install it.

Log in with `macbox login`, or set `MACBOX_API_KEY` (in a cloud agent, as an environment
secret).

## What your agent gets

| MCP tool | CLI | What it does |
|---|---|---|
| `build` | `macbox build` | Build for the iOS simulator (or macOS, for a Mac app) |
| `test` | `macbox test` | Run tests on a fresh simulator; one PASS/FAIL line per test |
| `screenshot` | `macbox screenshot` | Launch the last build and return a picture |
| `run` | `macbox run` | Launch the app and keep it running; returns a live link |
| `describe`, `tap`, `type`, `swipe`, `press_button`, `look` | `macbox ui ...` | Use the running app like a person |
| `stop` | `macbox stop` | End the running app |
| `report_problem` | `macbox feedback` | Tell the macbox team when something on our side is wrong |

For deeper work there is also `macbox mcp --xcode`: Sentry's open-source
[MobileBuildMCP](https://www.mobilebuildmcp.com/) Xcode tools (LLDB debugging, Swift packages,
simulator settings), running on the macbox Mac.

## How it works

`macbox` sends the files git tracks (never `.env` files unless you ask) to one Mac mini,
into your own macOS VM that only you use and that can't reach other VMs or our network.
Only changed files are sent after the first time, and the build cache stays, so the second
build is fast. Native iOS apps work today: Xcode projects and workspaces, Swift packages,
CocoaPods, XcodeGen. Not yet: signing, TestFlight, React Native, Flutter.

Full guide: https://macbox.ai/guide/ · Questions: [Discord](https://discord.gg/zukPCGsTnw)

## This repository

The open parts of macbox: the Claude Code plugin (`.claude-plugin/`, `skills/`, `.mcp.json`),
the `macbox` npm package (`npm/`, which downloads the CLI from api.macbox.build and checks
it against the published SHA256SUMS), and the MCP Registry entry (`server.json`). The macbox
service itself runs on our Macs.

MIT licensed.
