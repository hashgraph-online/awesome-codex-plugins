# resharper-cli-mcp

<!-- mcp-name: io.github.andypgray/resharper-cli-mcp -->

[![CI](https://github.com/andypgray/resharper-cli-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/andypgray/resharper-cli-mcp/actions/workflows/ci.yml) [![works with jb](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fandypgray%2Fresharper-cli-mcp%2Fbadges%2Fjb-contract.json "Checked daily against the latest stable ReSharper command-line tools")](https://github.com/andypgray/resharper-cli-mcp/actions/workflows/jb-contract.yml) [![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/andypgray/resharper-cli-mcp?label=openssf+scorecard)](https://scorecard.dev/viewer/?uri=github.com/andypgray/resharper-cli-mcp) [![OpenSSF Best Practices](https://img.shields.io/cii/summary/14370?label=openssf+best+practices)](https://www.bestpractices.dev/projects/14370) [![NuGet](https://img.shields.io/nuget/v/Zphil.ReSharperCli?logo=nuget&label=nuget)](https://www.nuget.org/packages/Zphil.ReSharperCli) [![NuGet downloads](https://img.shields.io/nuget/dt/Zphil.ReSharperCli?label=downloads)](https://www.nuget.org/packages/Zphil.ReSharperCli)

resharper-cli-mcp is a local MCP server that exposes ReSharper as a C# linter for Claude Code, Codex and other coding agents. It runs JetBrains' [ReSharper Command Line Tools](https://www.jetbrains.com/help/resharper/ReSharper_Command_Line_Tools.html) (`jb`) to inspect solutions and apply cleanup profiles using your `.DotSettings` and `.editorconfig` files. This project is unofficial and is not affiliated with or endorsed by JetBrains.

## What the server adds over just calling `jb` directly

The server runs `jb` for each call, manages its cache, and parses its SARIF report into markdown sized to the client's output budget.

- Issues come back as markdown grouped by file, re-rendered at lower detail until they fit the client's output budget.
- The cache is warmed when a client connects and a new worktree or clone is seeded from another checkout's warm cache.
- Runs are queued, as otherwise a second `jb` process can start building a new index while the first is still running.

## Quickstart

Use the .NET 10 SDK or later. The ReSharper CLI is free and runs without an IDE or a ReSharper license. Skip the first command if you already have `jb`.
If you plan to use the [Codex plugin](#install-as-a-codex-plugin) or [Claude Code plugin](#install-as-a-claude-code-plugin), skip the second command and follow the plugin instructions below.

```sh
dotnet tool install -g JetBrains.ReSharper.GlobalTools
dotnet tool install -g Zphil.ReSharperCli
```

In Codex CLI, register the globally installed server with one command.

```sh
codex mcp add resharper -- resharper-cli-mcp
```

For other clients, register `resharper-cli-mcp` as a stdio server with no arguments. Most clients take this entry in their MCP config file.

```json
{
  "mcpServers": {
    "resharper": {
      "command": "resharper-cli-mcp"
    }
  }
}
```

[![Install in VS Code](https://img.shields.io/badge/VS_Code-Install_Server-0098FF?style=flat-square&logo=visualstudiocode&logoColor=white)](https://insiders.vscode.dev/redirect/mcp/install?name=resharper&config=%7B%22type%22%3A%22stdio%22%2C%22command%22%3A%22resharper-cli-mcp%22%7D)
[![Install in Visual Studio](https://img.shields.io/badge/Visual_Studio-Install_Server-5C2D91?style=flat-square&logo=visualstudio&logoColor=white)](https://vs-open.link/mcp-install?%7B%22name%22%3A%22resharper%22%2C%22type%22%3A%22stdio%22%2C%22command%22%3A%22resharper-cli-mcp%22%7D)
[![Add to Cursor](https://img.shields.io/badge/Cursor-Install_Server-000000?style=flat-square&logo=cursor&logoColor=white)](https://cursor.com/en/install-mcp?name=resharper&config=eyJjb21tYW5kIjoicmVzaGFycGVyLWNsaS1tY3AifQ==)
[![Add to LM Studio](https://img.shields.io/badge/LM_Studio-Install_Server-4338CA?style=flat-square&logo=lmstudio&logoColor=white)](https://lmstudio.ai/install-mcp?name=resharper&config=eyJjb21tYW5kIjoicmVzaGFycGVyLWNsaS1tY3AifQ%3D%3D)

The [install guide](https://github.com/andypgray/resharper-cli-mcp/blob/main/llms-install.md) gives the file and entry for Claude Code, Codex CLI, Visual Studio, VS Code, Cursor, Rider, Junie and Cline.

Build a fresh checkout before inspecting it. Both ReSharper commands run with `--no-build`. If the server's working directory contains multiple solutions or none, set [`JB_SOLUTION_PATH`](#configuration). For a read-only first call, ask your agent to inspect the solution for warnings.

### Install as a Codex plugin

The plugin runs a pinned release of the server through `dotnet dnx`. Install `jb` and the .NET 10 SDK or later.

```sh
codex plugin marketplace add andypgray/resharper-cli-mcp
codex plugin add resharper-cli-mcp@resharper-cli-mcp
```

Codex starts the server inside the plugin's directory, so it cannot discover your solution. Add a line like this to your project's `AGENTS.md` so Codex resolves the path in each checkout.

> On every ReSharper tool call, pass the absolute path to the solution in the current checkout as `solutionPath`.

Run `codex plugin marketplace upgrade resharper-cli-mcp` to refresh the marketplace.

### Install as a Claude Code plugin

The plugin runs a pinned release of the server through `dotnet dnx`. Install the .NET SDK and `jb`, then run these commands in Claude Code.

```text
/plugin marketplace add andypgray/resharper-cli-mcp
/plugin install resharper-cli-mcp@resharper-cli-mcp
```

Run `claude plugin update resharper-cli-mcp@resharper-cli-mcp` to update the plugin.
If `global.json` pins an SDK older than .NET 10, `dotnet dnx` cannot start the server there.
Install the global tools outside the repository and use the [manual configuration](https://github.com/andypgray/resharper-cli-mcp/blob/main/llms-install.md#claude-code).

### Install as a Claude Desktop extension

Install the .NET 10 runtime or later and `jb`. Open the `.mcpb` bundle from the [latest release](https://github.com/andypgray/resharper-cli-mcp/releases/latest). Set **Solution file** to your `.sln` or `.slnx` because Claude Desktop starts the server outside the repository. Use **Run cap** to change the timeout.

## Tools

| Tool | Mutates files | What it does |
|---|---|---|
| `resharper_inspect` | no | Runs `jb inspectcode` and returns the issues, grouped by file. |
| `resharper_cleanup` | yes | Runs `jb cleanupcode` on the given files and reports which ones changed on disk. |
| `resharper_reset_cache` | no (deletes caches) | Drops the solution's ReSharper cache so the next run starts cold, or reclaims the cache a deleted checkout left behind. |

`resharper_inspect` takes `files` globs, solution-relative or absolute, and a `severity` of `Suggestion`, `Warning` (the default) or `Error`. At `severity=Suggestion` a response reads:

```text
Found 2 issue(s) across 1 file(s):

### /repo/src/HomeController.cs
- **Line 8** [WARNING] `RedundantUsingDirective`: Using directive is not required by the code and can be safely removed.
- **Line 24** [SUGGESTION] `FieldCanBeMadeReadOnly.Local`: Field can be made readonly.
```

`report=Markdown` writes every issue with its own message to a file under the system temp directory. The response names the file, unless a very small `MAX_MCP_OUTPUT_TOKENS` cuts it off before the end of the path. Just before the server writes a report, it tries to delete the ones more than seven days old, and it deletes none at any other time. `detail` caps how detailed the response may be, down to a one-line `Minimal`, so `detail=Minimal report=Markdown` surveys a legacy solution in one call.

`resharper_cleanup` changes style: formatting, using directives, `var` style, modifier order, redundant qualifiers and parentheses, braces. One case can break a build: a file more than one project compiles can lose a `using` that one of them needs. The result says to build first when a `.cs` or `.vb` file the call named was rewritten, or could not be hashed before or after the run, and more than one project in its language may compile it: a project whose directory holds the file, or one with a `Compile Include` that could name it. That reading ignores `Compile Remove`, so it can also flag a file only one project compiles. A cleanup with `Built-in: Reformat Code`, which leaves usings alone, carries no such note. A wildcard entry and a file of any other kind are not checked, and a cleanup stopped at the cap says to build before relying on the files it reached. Without a `profile` argument it uses the profile named under `SilentCleanupProfile` in the solution's settings, then `Built-in: Full Cleanup`. When the settings file it reads that profile from exists and cannot be read, the call fails before the cleanup starts and names the file. Where Full Cleanup would churn legacy code, name a narrower profile there. Every call then uses it, including calls from an agent that does not know it exists.

For a codebase with no style settings yet, start from ReSharper's [Detect Code Style Settings](https://blog.jetbrains.com/dotnet/2018/12/05/detection-code-styles-naming-resharper/), or in Rider [Auto-Detect Code Style Rules](https://www.jetbrains.com/help/rider/Code_Syntax_Style.html). The `derive_style_guide` prompt walks an agent through the same job without an IDE.

## Configuration

Set these in the client config's `env` block. All are optional. The `JB_` variables are passed on to `jb`, and the `RESHARPER_MCP_` ones govern the server itself.

| Variable | Default | Purpose |
|---|---|---|
| `JB_SOLUTION_PATH` | discovered | Solution to use when the working directory has none or several; the `solutionPath` tool argument overrides it for one call. |
| `JB_SETTINGS_PATH` | none | A `.DotSettings` file, mounted as a Custom layer above the solution's and every project's settings unless it is the solution's own or the global one. |
| `JB_CACHE_HOME` | `~/.jb-cache` | ReSharper cache directory. |
| `JB_EXTENSIONS` | none | Semicolon-separated ReSharper plugin IDs to load. |
| `JB_EXTENSION_SOURCE` | `jb`'s own | Custom NuGet source for those plugins. |
| `RESHARPER_MCP_TIMEOUT_SECS` | `600` | Cap in seconds on one `jb` run, and on the wait for one already in flight, clamped to 60–86,400. |
| `RESHARPER_MCP_PREWARM` | on | `off` disables the cache pre-warm when a client connects. |
| `RESHARPER_MCP_CACHE_RECLAIM` | on | `off` keeps the cache of a worktree or clone that no longer exists, which the server otherwise deletes when a client connects. |
| `RESHARPER_MCP_CLEANUP_FILTER` | on | `off` makes every cleanup load the solution as it was given, with no solution filter of the files' projects written by the server. |
| `RESHARPER_MCP_LOG_LEVEL` | `Warning` | Level for the rolling file log: `Verbose`, `Debug`, `Information`, `Warning`, `Error` or `Fatal`. The Microsoft names `Trace` and `Critical` also work, and any value it does not recognise falls back to `Warning`. |
| `MAX_MCP_OUTPUT_TOKENS` | 25,000 characters | Client output budget that responses are reduced to fit, at 2.5 characters per token. |

The solution comes from the `solutionPath` argument, then `JB_SOLUTION_PATH`, then the one `.sln` or `.slnx` in the working directory, with no walk up to a parent. A server that a plugin host starts inside the plugin's own directory, as Codex does, discovers none and needs an absolute path. The first two also accept a solution filter (`.slnf`), whose settings are read from the solution it names. Logs roll daily under `%LOCALAPPDATA%\Zphil.ReSharperCli\logs` on Windows, and the platform equivalent elsewhere.

Two guides go deeper, and the server serves both as MCP resources for an agent to read. The [setup guide](https://github.com/andypgray/resharper-cli-mcp/blob/main/src/Zphil.ReSharperCli/Resources/setup-guide.md) (`resharper://guides/setup`) covers discovery, the cache, run times and output limits. The [configuration guide](https://github.com/andypgray/resharper-cli-mcp/blob/main/src/Zphil.ReSharperCli/Resources/configuration-guide.md) (`resharper://guides/configuration`) covers settings layers, cleanup profiles, and keeping a deliberate style from being reverted.

## Cleanup reminder hook

The single end-of-task cleanup is easy for an agent to forget. This Claude Code [PostToolUse hook](https://code.claude.com/docs/en/hooks) adds a one-line reminder to the agent's context after each `.cs` or `.razor` edit. It never edits code or calls the tool, so the agent still decides when to clean up. Add it to `.claude/settings.json`; the command needs a POSIX shell, which on Windows is Git Bash:

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "grep -qiE '\"file_path\"[[:space:]]*:[[:space:]]*\"[^\"]*\\.(cs|razor)\"' && printf '%s' '{\"hookSpecificOutput\":{\"hookEventName\":\"PostToolUse\",\"additionalContext\":\"When this task is done, batch every edited .cs/.razor file into one resharper_cleanup call.\"}}' || true"
          }
        ]
      }
    ]
  }
}
```

## Privacy Policy

resharper-cli-mcp collects nothing. It has no telemetry, analytics, accounts or remote logging, and it makes no network calls of its own. Each tool call runs the `jb` on your machine, and the results go back over stdio to the MCP client that started the server.

Everything the server writes stays on that machine: its diagnostic log, the inspection reports a call asks for, and bookkeeping files beside ReSharper's caches. The log and the reports can contain absolute paths and the rule IDs and messages read from your solution. [PRIVACY.md](https://github.com/andypgray/resharper-cli-mcp/blob/main/PRIVACY.md) is the full policy, with where each file lives and how long it is kept.

## Contributing

Contributions are welcome. Bug reports reproduced on a public solution, MCP client-compatibility fixes, and improvements to discovery or output formatting land best. [CONTRIBUTING.md](https://github.com/andypgray/resharper-cli-mcp/blob/main/CONTRIBUTING.md) covers the development setup and the test architecture, and [SECURITY.md](https://github.com/andypgray/resharper-cli-mcp/blob/main/SECURITY.md) covers reporting a security issue privately.

## License

MIT; see [LICENSE](https://github.com/andypgray/resharper-cli-mcp/blob/main/LICENSE).

JetBrains and ReSharper are trademarks of [JetBrains s.r.o.](https://www.jetbrains.com) This project is an independent wrapper of their [ReSharper Command Line Tools](https://www.jetbrains.com/resharper/features/command-line.html), which ship under JetBrains' own license.
