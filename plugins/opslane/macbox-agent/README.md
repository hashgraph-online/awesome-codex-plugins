<p align="center"><img src="logo.png" width="96" alt="macbox"></p>

<h1 align="center">macbox</h1>

<p align="center"><b>A real Mac for your coding agent.</b><br>
Develop native iOS and macOS apps with Claude Code, Codex or Cursor.
Use local skills on your machine and run builds and tests on a remote Mac.</p>

<p align="center">
<a href="https://www.npmjs.com/package/macbox"><img src="https://img.shields.io/npm/v/macbox" alt="npm"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT"></a>
<a href="https://discord.gg/zukPCGsTnw"><img src="https://img.shields.io/badge/discord-join-5865F2" alt="Discord"></a>
<a href="https://glama.ai/mcp/servers/opslane/macbox-agent"><img src="https://glama.ai/mcp/servers/opslane/macbox-agent/badges/score.svg" alt="macbox MCP server on Glama" height="20"></a>
</p>

## Free Apple development skills

Use these skills with an existing Xcode checkout, a CI log or source files on Linux or Windows.
Local analysis needs no macbox account, CLI or Mac minutes. Your coding agent's own terms apply.

| Skill | Try asking |
|---|---|
| [ios-skills](skills/ios-skills/SKILL.md) | Fix the duplicate screen when the same universal link arrives twice. Add a regression test. |
| [macos-skills](skills/macos-skills/SKILL.md) | Make Save target the focused document and verify it with two windows open. |
| [apple-test-triage](skills/apple-test-triage/SKILL.md) | Find the first actionable failure in this CI log and give me the smallest rerun. |

Install all three with [skills.sh](https://skills.sh), or keep just the names you need.

```sh
npx skills add opslane/macbox-agent --skill ios-skills macos-skills apple-test-triage
```

## Remote verification

Keep working on your Mac while an agent verifies a branch, or run Xcode from a cloud
workspace. The [macbox skill](skills/macbox/SKILL.md) uses the CLI to send your project
to a remote Mac. Remote jobs require sign-in and use Mac minutes. Native macOS apps
support unsigned builds and tests. Live sessions and simulator screenshots are iOS only.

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

Your first **30 minutes of Mac time** are free. No credit card required.
These minutes never expire or renew. We round each job down to whole minutes,
so a 67-second test uses one minute. When you run out, [choose a plan](https://macbox.ai/#pricing)
to keep going. Pro costs $20/month for 400 minutes and Max costs $100/month for 5,000.

## Set up

The quickest way: tell your agent

> Set up macbox by following https://api.macbox.ai/guide/

Or pick your client:

**Claude Code (plugin: skills + MCP tools)**

```sh
claude plugin marketplace add opslane/macbox-agent
claude plugin install macbox@macbox
```

**Codex (plugin: skills)**. Remote commands also need the macbox CLI.

```sh
codex plugin marketplace add opslane/macbox-agent
codex plugin add macbox@macbox
```

**Any MCP client** (Codex, Cursor, Claude Desktop, VS Code, ...). Install the CLI and
log in first, as shown below:

```json
{
  "mcpServers": {
    "macbox": { "command": "macbox", "args": ["mcp"] }
  }
}
```

**The CLI** (macOS, Linux or Windows through WSL):

```sh
curl -fsSL https://api.macbox.ai/install.sh | sh
macbox login
macbox setup      # installs the skill for Claude Code and Codex, and notes in CLAUDE.md / AGENTS.md
```

**Just the remote macbox skill** (Claude Code, Codex, Cursor, Gemini CLI, OpenCode, and
[more](https://skills.sh)):

```sh
npx skills add opslane/macbox-agent --skill macbox
```

If the CLI isn't set up yet, the skill sends your agent to the guide to install it.

Log in with `macbox login`, or set `MACBOX_API_KEY` (in a cloud agent, as an environment
secret).

## Try the counter app

[Run a small SwiftUI app and its UI test](examples/Counter).
Check the upload locally, then build on a remote Mac, tap the increment button
and verify the count on screen. The [MCP setup guide](https://macbox.ai/docs/mcp/)
covers Claude Code, Codex and Cursor. For a local checkout, run the stdio server
where your project and login are available.

## What your agent gets

| MCP tool | CLI | What it does |
|---|---|---|
| `build` | `macbox build` | Build for the iOS simulator (or macOS, for a Mac app) |
| `test` | `macbox test` | Run tests on a fresh iOS simulator or on macOS |
| `screenshot` | `macbox screenshot` | Launch the last build and return a picture |
| `run` | `macbox run` | Launch the app and keep it running; returns a live link |
| `describe`, `tap`, `type`, `swipe`, `press_button`, `look` | `macbox ui ...` | Use the running app like a person |
| `stop` | `macbox stop` | End the running app |
| `report_problem` | `macbox feedback` | Tell the macbox team when something on our side is wrong |

For deeper work there is also `macbox mcp --xcode`: Sentry's open-source
[MobileBuildMCP](https://www.mobilebuildmcp.com/) Xcode tools (LLDB debugging, Swift packages,
simulator settings), running on the macbox Mac.

## What you can run

- **Native iOS** — Xcode projects and workspaces, Swift packages, CocoaPods and XcodeGen.
  Run tests and interact with the iOS Simulator. Physical device testing is unavailable.
- **[React Native and Expo](https://macbox.ai/docs/projects/#react-native-and-expo)** — put
  `package.json` and the package manager lockfile at the repository root. Run
  `macbox run` again after JavaScript changes. Flutter is unsupported.
- **macOS** — unsigned builds and tests. Live interaction and screenshots are iOS only.
- **[Preparing for TestFlight](https://macbox.ai/docs/testflight/)** — `macbox build --device-build`
  exports an unsigned iPhone build. The experimental `macbox sign` command runs locally
  on Linux for a single app with basic entitlements. Keep signing credentials off the
  remote Mac. Upload the signed IPA to Apple separately.

## Before uploading

Run `macbox build --dry-run` from your project. The CLI scans the Git checkout,
including new files that Git does not ignore. Check for secrets in `.xcconfig`
files, which can be included even when ignored. [Review the upload rules](https://macbox.ai/docs/projects/#review-the-upload).
Keep the live simulator link private and run `macbox stop` when finished.

Full guide: https://api.macbox.ai/guide/ · Questions: [Discord](https://discord.gg/zukPCGsTnw)

## This repository

The open parts of macbox: the Claude Code plugin (`.claude-plugin/`, `skills/`, `.mcp.json`),
the `macbox` npm package (`npm/`, which downloads the CLI from api.macbox.ai and checks
it against the published SHA256SUMS), and the MCP Registry entry (`server.json`). The macbox
service itself runs on our Macs.

MIT licensed.
