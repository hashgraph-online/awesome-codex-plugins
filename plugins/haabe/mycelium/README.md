# Mycelium plugin

This folder is the plugin form of [Mycelium](https://github.com/haabe/mycelium): the skills, hooks,
engine, schemas and scripts Claude Code loads when you install it. It also runs on Codex, Cursor and
opencode; see [install paths](https://github.com/haabe/mycelium/blob/main/docs/install-paths.md).

## Install

```
/plugin marketplace add haabe/mycelium
/plugin install mycelium@haabe-mycelium
```

Then run `/mycelium:start` in your project. [Get started](https://github.com/haabe/mycelium/blob/main/docs/get-started.md) walks through it.

## What it sends out, and where

Mycelium sends data out of your machine, some of it without you starting it.

**To the company that runs your agent's model.** Everything your agent reads goes there, under that
company's policy: your code, Mycelium's files in your project, and your answers to its questions.

**To GitHub, automatically.** If your project has a `.github/workflows/` directory and the GitHub CLI
(`gh`) is installed and logged in, a hook (`ci-signal.sh`) sends your repository and branch name to
GitHub and asks for the latest CI result, at session start and occasionally when a response ends. A
failed build is then reported in the session that caused it. It uses `gh`'s own login and is
rate-limited. Turn it off with `MYCELIUM_CI_SIGNAL=off`.

**To other services, when a skill runs.** You can start a skill, and your agent can start one too when
it judges that the skill fits.

- `/mycelium:metrics-pull` asks the sources you confirmed in `/mycelium:metrics-detect` (for example
  GitHub, Plausible or Stripe) for your numbers, signed in with the credentials you set up for each.
  It also sends your repository's name to Hacker News's search API (hn.algolia.com) to find mentions.
  For a source it has no instructions for yet, your agent looks up that service's documentation online.
- `/mycelium:canvas-health` requests each link cited in your canvas and docs, at most once every 14
  days, to check that it still resolves.
- `/mycelium:theory-fidelity` has your agent search the web and fetch pages to check sources.
- `/mycelium:canvas-sync` runs `git pull` on your repository.
- `/mycelium:setup` installs PyYAML, jsonschema and referencing from PyPI, if you accept.
- `/mycelium:migrate-from-legacy`, for a project with the old copied-in install, runs that install's
  own script, which can download Mycelium's files from GitHub with `npx degit`.

`/mycelium:a11y-check` may suggest tools (`npx axe`, `lighthouse`, `pa11y`) for you to run; it does not
run them. `integrations/opencode/check-tool-calling.py`, which you run by hand, sends a short test
prompt to the Ollama server named in `OLLAMA_HOST`.

Mycelium's author runs none of these services and gets no copy of what is sent to them.
[`PRIVACY.md`](https://github.com/haabe/mycelium/blob/main/PRIVACY.md) has the same list in more detail.

## What it adds

- **Skills** under `skills/`, invoked as `/mycelium:<name>`.
- **Hooks** registered in `hooks/hooks.json`, which Claude Code runs on its own events. Some can
  refuse a tool call; the rest warn or log. [`hooks/README.md`](hooks/README.md) describes each one.
- No agents, no MCP servers, no binaries.

It does not edit your project's own files (CLAUDE.md, README.md, LICENSE). It writes its own files
to a `.claude/` folder in your project, which `/mycelium:start` or `/mycelium:setup` creates. `/mycelium:setup` offers an
`AGENTS.md` at your project root. Everything it runs, reads, writes and connects to is stated in
[`PRIVACY.md`](https://github.com/haabe/mycelium/blob/main/PRIVACY.md).

## Where it names itself in your work

Two outputs carry lines about Mycelium, with links to its repository. Both are optional.

- `/mycelium:receipt-render` writes a page you may hand to someone. It ends with a line saying it was
  produced with Mycelium and a line inviting the reader to post on Mycelium's GitHub discussions. The
  skill tells you so and leaves both out if you say so (`--no-origin`).
- `/mycelium:setup` offers an `AGENTS.md` whose text says the project uses Mycelium. In a run with
  nobody to ask, it writes one if the project has none.

## Logs in your project

In a project that uses Mycelium (one with `.claude/canvas/` or `.claude/diamonds/`, which
`/mycelium:start` creates), the hooks keep logs in `.claude/state/`. They hold the paths of files the
agent opened and changed, names from its web searches, which guard rules fired, and that a command
failed. Its exit code and program name, never the command or its output. A command is kept only if
you set `MYCELIUM_LEDGER_TRIGGER=on`, and then with obvious secrets masked. Activity logs keep 90 days
(`MYCELIUM_LOG_RETENTION_DAYS` changes it, `0` keeps all). Any hook that finds the folder without an
ignore file writes one. In a project without Mycelium the hooks stop at once and keep no log. Every log, and what
one line holds, is listed in
[`PRIVACY.md`](https://github.com/haabe/mycelium/blob/main/PRIVACY.md#the-logs-the-hooks-keep).

## Architecture cut

| Lives in the plugin (versioned, replaced on update) | Lives in your project (state, yours, committed) |
|---|---|
| `skills/` | `.claude/canvas/*.yml` |
| `hooks/` | `.claude/diamonds/` |
| `engine/`, `harness/` | `.claude/memory/`, `.claude/harness/decision-log.md` |
| `schemas/` | `.claude/evals/` |
| `scripts/` | `.claude/jit-tooling/active-metrics.yml` |

`/mycelium:setup` creates the project-state folders from templates shipped with the plugin.

## Local testing

From the `haabe/mycelium` repo:

```
claude --plugin-dir ./plugins/mycelium
```

Then `/mycelium:ping` should return `MYCELIUM_PLUGIN_LOAD_OK`.

## Sources

- [Claude Code plugins reference](https://code.claude.com/docs/en/plugins-reference)
- [Plugin marketplaces](https://code.claude.com/docs/en/plugin-marketplaces)
