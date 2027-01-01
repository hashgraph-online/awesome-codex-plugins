# TokenOps for Codex

**Why am I hitting my Codex limit?** One skill names the prompts that cost you the most, says why,
and what to change. Read from your own Codex session logs, on your machine. Same engine as
[TokenOps for Claude Code](../claude-code/README.md).

**Works in:** the Codex CLI and the Codex VS Code extension (doctor and saver mode). The Codex
desktop app is not tested yet.

```
$tokenops:doctor

  Why am I hitting my limit?   (last 7 days, 9 sessions, 41 prompts, $3.20 at API list prices)

  Your 3 most expensive prompts  (48% of usage)

  #1  Thu 00:12  shop-api  "The test in test_calc.py fails. Run i..."
      ##########.......... 49% of that 5-hour window  |  6x your typical prompt
      CACHE EXPIRED  away 1h 10m, past the ~10m cache: one call re-sent your
                     whole 120k-token conversation uncached, at 10x the cached price
  ...
```

## Install

```
codex plugin marketplace add theagentplane/tokenops --ref stable
codex plugin add tokenops@tokenops
```

Run these in a terminal, not inside a Codex session: Codex's sandbox cannot reach your Codex home
folder. On Windows, if PowerShell refuses to run `codex.ps1`, type `codex.cmd` instead of `codex`.
To update, `codex plugin marketplace upgrade tokenops`. Restart Codex after either.

`--ref stable` pins the install to releases: the `stable` branch moves only when TokenOps is released,
so Codex does not re-pull the plugin, and ask you to trust its hooks again, on every change to `main`.
Installed before 2.12.0 without it? Run `codex plugin marketplace remove tokenops`, then the two
commands above.

Then, in Codex:

| Skill | What it does |
|---|---|
| `$tokenops:doctor [days]` | Where your usage goes and what to change (last 7 days by default) |
| `$tokenops:doctor --card` | Also write a small picture of the summary, to share |
| `$tokenops:saver on\|off\|status` | Saver mode (below) |
| `$tokenops:saver-eval` | What each saver saved or cost you |
| `$tokenops:send-diagnostics` | Review, then send, why a saver cost you more (below) |
| `$tokenops:prices status\|refresh\|auto on\|auto off` | How old the prices are; refresh them |

Codex plugins ship skills, not slash commands, so the commands are skills (`$name`). Needs Python
3.9+; nothing to `pip install`. From a terminal, `python scripts/tokenops_cli.py doctor` in this
folder runs the same report.

**Sandbox:** the skills that change something (`saver on`, `off`, `set`, `cap`, `trim`, `prices` and
`send-diagnostics`) save to `~/.tokenops/codex`, which Codex's sandbox cannot write, so Codex asks to
run them outside the sandbox. Approve it. The skills call the CLI by its full path, so they work
from any folder. On Windows the sandbox also cannot start the Microsoft Store `python` alias, so
install Python from python.org if Codex says Python is missing.

## Saver mode

New to savers? The [savers guide](../../docs/savers.md) explains each one, with the commands for every agent.

`$tokenops:saver on` turns on the hooks. Off by default; every hook fails open.

- **Resume guard.** OpenAI caches your conversation automatically. After a long break the cache
  is gone, and the next message sends the whole conversation uncached, at 10x to 20x the cached
  price. The guard holds that message once, says what it will cost, and suggests `/new` with a short
  note. Sending it again goes through. On a ChatGPT plan it holds after 2 hours: the cache often
  lasts longer than OpenAI's 30-minute minimum, but is mostly gone by then. With an API key it holds
  after that minimum (10 minutes for models before GPT-5.6).
- **Smart RTK.** With [RTK](https://github.com/rtk-ai/rtk) installed, shell commands are rewritten
  to their compact RTK form, except file reads, diffs and the test run after a failing one. Off on
  Windows for now: Codex runs commands there as a separate user, where RTK 1.2.0 stops with an error.
- **Spend caps.** `$tokenops:saver cap 5` stops the agent once this session has spent $5, at API list prices, even
  in the middle of a run: the tool that is running finishes, every later one is refused, and the agent
  sums up what is done and what is left. Messages are held until you go on with `$tokenops:saver cap +5`
  ($5 more from now) or `$tokenops:saver cap off`. Codex's own hosted
  tools, such as web search, cannot be refused.
  - Over a time: `cap 5 day`, `cap 20 week`, or `cap 10 8h` for the next 8 hours.
  - On one thing: `cap 20 week project` for this folder, `cap 5 day model opus` for models named opus.
  - From now, not from the session's start: `cap 10 session now`.
  - `codex exec` shows no reason when a message is held: the turn is empty and the exit code is 0.
  - You can set several. `$tokenops:saver status` numbers them; `cap off 2` removes one.
- **Output trim.** A command's output over about 8,000 tokens is cut to its start and end, with a
  note on how to read the rest. `$tokenops:saver trim 4000` sets the size (2,500 tokens or more),
  `$tokenops:saver trim off` turns it off. When Codex runs the command from a script, as it often
  does, the output is left whole: replacing it would stop the script. Codex gets a note to read less
  next time instead, and no saving is counted.
- **Loop guard.** When Codex repeats a call that keeps returning the same thing it is told so, then
  its turn is stopped. Codex ignores that stop for a command in a script, so there it is told to stop
  and ask you.

**Codex asks you to trust plugin hooks.** Installing the plugin does not run its hooks until
you trust all four:

- **VS Code extension or Codex app:** open Codex's Settings > Hooks, then trust TokenOps.
- **Codex terminal:** type `/hooks`. This command is only in the terminal.

Then start a new chat. Codex asks again after every plugin update, even when the hooks themselves are
the same, and until then skips them without an error. `$tokenops:saver status` and the doctor warn
when your last Codex session ran without them. Plugins with hooks are not listed in the public
Codex plugin directory, which is why the install uses this repository's marketplace.

- **Unused MCP servers.** `$tokenops:saver set mcp on` (off until you ask) switches off, at a
  session's start, the MCP servers you have set up for 7 days and not called in them. It uses
  `enabled = false` in the `config.toml` that sets the server up, so it covers every project.
  Codex's logs do not say when a server fails to start, so only unused servers are found. It takes
  effect from the next session and tells you what it did. `$tokenops:saver mcp` shows what it did
  and would do, changing nothing; `$tokenops:saver mcp restore <name>` (or `all`) turns a server
  back on, and TokenOps then leaves it alone for 14 days. Set another period with `{"mcp":
  {"unused_days": 14}}` in the settings file.

### Settings, per saver

Savers here: `resume_guard`, `rtk`, `trim`, `loop_guard`, `cap`, `prune`, `mcp`. Each is on unless you turn it off, except that `prune` (hides comments and docstrings in code the agent reads) and `mcp` are off until you ask; `cap` acts once you set an amount.

`$tokenops:saver status` lists them, and `$tokenops:saver set <saver> on|off|ab` changes one, for example
`$tokenops:saver set rtk off`. The settings file is `~/.tokenops/codex/config.json`; edit it by hand if you prefer:

```json
{"saver": true, "savers": {"rtk": "ab", "trim": "off"}}
```

### What each saver saved or cost you

Set a saver to `ab` and it runs in a random half of your new sessions. `$tokenops:saver-eval` then compares
usage per prompt between the two halves and shows, per saver, the tokens and dollars saved or added,
and how sure that is: under 10 sessions on each side it says the sample is small. It names the savers
that cost you extra. It then asks before it turns any off; nothing changes by itself.
Usage only: it cannot see whether the work went as well.

## Send diagnostics

If a saver costs you more than it saves, you can help us find out why, without sharing your logs.

1. `$tokenops:send-diagnostics start 7d` starts a window of 1 to 30 days. Work as usual; `stop` ends it early.
2. `$tokenops:send-diagnostics review`, once it has ended (a new session says so, once), shows a
   short table with everything that would be sent: ranges such as "$5-20", each saver's setting and
   result, and where extra cost came from. Never prompts, output, paths, commands or project names.
3. `$tokenops:send-diagnostics send` sends exactly that to a Google Form the TokenOps maintainers run. Or
   `discard` it. Nothing is ever sent by itself, and with `DO_NOT_TRACK` set it refuses to send.

[TELEMETRY.md](../../TELEMETRY.md) lists every field.

## How it reads your usage

Codex writes each session to `~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl` (`$CODEX_HOME` if
set). Each model response is a `token_usage_record` line; older Codex versions only write
`token_count` events, which the reader uses instead. OpenAI counts cached tokens inside the input
count and reasoning inside the output count; TokenOps separates cached input and prices it at the
cache-read rate. A response copied into a forked session is counted once.

- **First message after a break:** 20,000+ uncached input tokens, at least half the conversation,
  more than 10 minutes after the previous call.
- Prices come from TokenOps' price book (`src/tokenops/framework/pricing.py`), dated; see
  `$tokenops:prices`.

## What it runs, reads and stores

- **Runs:** Python with the scripts in this folder, standard library only, and `rtk rewrite` when
  saver mode is on and RTK is installed.
- **Reads:** your Codex session logs, and `~/.codex/hooks.json`, `config.toml` and `AGENTS.md` to
  see whether RTK or caveman is already set up.
- **Stores:** saver settings and per-session A/B draws in `~/.tokenops/codex`
  (`$TOKENOPS_DATA` if set).
- **Sends:** nothing by itself. Only a price refresh you ask for (one GET of LiteLLM's public price
  file), and diagnostics you reviewed and sent with `$tokenops:send-diagnostics send`.

## Development

The `tokenops_core` folder here is generated from `integrations/core`: edit the core, then run
`python scripts/sync-agent-plugins.py`. Tests: `python -m pytest tests/codex`.
