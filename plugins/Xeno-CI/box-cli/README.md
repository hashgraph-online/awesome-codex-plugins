# box

[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/xeno-ci/box-cli)

**iOS and Android builds and tests for your coding agent, from any machine.** Claude Code, Codex, Cursor or any MCP client runs `box build`, `box test` or `box screenshot` from Windows, Linux or macOS; the iOS job runs in Xcode on a real Mac, the Android job on an emulator, and the result comes back to the agent: compile errors as `file:line`, one line per test, screenshots, and a running app it can read, tap, type into and swipe.

## Set up

The quickest way: paste this into your agent

> Set up XenoCI Box with https://docs.xenoci.com/setup

Or pick your client:

**Claude Code (plugin: skill + MCP tools)**

```sh
claude plugin marketplace add Xeno-CI/box-cli
claude plugin install box@xenoci
```

**Codex (plugin: skill)**, with the box CLI installed (below):

```sh
codex plugin marketplace add Xeno-CI/box-cli
codex plugin add box@xenoci
```

**Any MCP client** (Cursor, Claude Desktop, VS Code, Codex, ...), with Node 18+:

```json
{
  "mcpServers": {
    "box": { "command": "npx", "args": ["-y", "@xenoci/box", "mcp"] }
  }
}
```

**The CLI** (Windows, Linux and macOS, x64 and arm64):

```sh
npm install -g --prefix ~/.local @xenoci/box   # without Node: see https://docs.xenoci.com/ios/install
box login        # GitHub sign-in; your first sign-in adds $10 of credit, good for 1 year (once per GitHub account). That is about 200 iOS minutes or 500 Android minutes.
box setup        # box notes in CLAUDE.md / AGENTS.md, the skill for Claude Code and Codex, a Cursor rule
```

**Just the skill** (Claude Code, Codex, Cursor, Gemini CLI, OpenCode and [more](https://skills.sh)):

```sh
npx skills add Xeno-CI/box-cli
```

If the CLI is not installed yet, the skill tells your agent how to install it.

Sign in with `box login` (or the MCP `login` tool), or set `BOX_API_KEY` as a secret in a cloud agent.

## What your agent gets

| MCP tool | CLI | What it does |
|---|---|---|
| `build` | `box build` | build for the simulator or emulator (`--device-build`: unsigned Release build) |
| `test` | `box test` | build and run tests on a fresh simulator or emulator |
| `screenshot` | `box screenshot` | launch the app and return a picture (dark mode, other languages, video, compare with the last run) |
| `run` | `box run` | build and keep the app open |
| `describe`, `tap`, `type`, `swipe`, `press_button`, `look` | `box ui ...` | use the running app like a person |
| `debug` | `box debug` | launch under LLDB and return the stack and variables at breakpoints (iOS) |
| `exec` | `box exec` | run a shell command in the project folder on the selected platform |
| `why` | `box why` | where, why and fix for a failed job |
| `logs`, `stop` | `box logs`, `box cancel` | a job's output, stop a job or the open app |
| `status`, `usage`, `topup` | `box status`, `box usage`, `box topup` | balance and running jobs, charges, the top-up link |
| `login` | `box login` | GitHub sign-in |
| `report_problem` | `box feedback` | tell us when something on our side is wrong |

`box --help` and `box <command> --help` list every option. `--json` prints machine-readable output. Exit codes: 0 ok, 1 your build or tests failed, 2 bad usage or a local problem, 3 our side or your account.

## How it works

`box` sends the project folder (changed files only, `.gitignore` respected, `.env` never sent) to our machines and runs the job there: Xcode on a real Mac for iOS, an emulator on Linux for Android. Results are saved under `.box/out/<job>/` in your project. When a command fails, box sends a short error report (command, exit code, timings, version, OS, error code; no code, file contents, paths or environment values); turn it off with `box telemetry off`, `BOX_TELEMETRY=0` or `DO_NOT_TRACK=1`.

## Pricing

Prepaid USD balance; only the time a build or test runs is charged, per started minute. `box status` shows your balance and the current per-minute rates, and https://xenoci.com lists the prices. Your first sign-in adds $10 of credit, good for 1 year (once per GitHub account). That is about 200 iOS minutes or 500 Android minutes.

## This repository

The open parts of box: the Claude Code plugin (`.claude-plugin/`, `skills/`, `.mcp.json`), the Codex plugin (`.codex-plugin/`, `.agents/plugins/`), the `@xenoci/box` npm package (`npm/`, which carries the CLI binaries inside the package, checked against SHA256SUMS when it is published), the MCP Registry entry (`server.json`), `install.sh` and `install.ps1`. The CLI source and the service are not published here.

Report bugs and ask questions in [Issues](https://github.com/Xeno-CI/box-cli/issues), or run `box feedback "<note>"` to send a note with your last job attached. By using box you agree to the [Terms](https://xenoci.com/terms) and [Privacy Policy](https://xenoci.com/privacy). box is made by IDEALAB. MIT licensed.

---

Apple, Mac, macOS, iPhone, Xcode, Swift and SwiftUI are trademarks of Apple Inc., registered in the U.S. and other countries and regions. box is an independent service and is not affiliated with, sponsored or endorsed by Apple Inc.
