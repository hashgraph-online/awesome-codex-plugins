# Caprock Skills

### Agent skills for Claude Code, Codex, OpenCode and Cursor: plan, review, loops, worktrees, cost and session handoff.

Plain `SKILL.md` files in the open [Agent Skills](https://agentskills.io) format, so one skill works
in every agent that reads the standard. Free, open source (Apache-2.0), and nothing runs when you
install them: a skill is instructions your agent reads when the task matches.

They come from Caprock's developer, out of the work of running several coding agents every day
in [Caprock](https://github.com/dspv/caprock), the free desktop app that runs Claude Code, Codex,
OpenCode and Gemini CLI side by side. The skills work without Caprock.

[![license](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![CI](https://github.com/dspv/skills/actions/workflows/ci.yml/badge.svg)](https://github.com/dspv/skills/actions/workflows/ci.yml)

## Install

**Claude Code**, as a plugin from this repository's marketplace:

```text
/plugin marketplace add dspv/skills
/plugin install caprock-skills@dspv-skills
```

**Codex, OpenCode, Cursor** (and Claude Code without the plugin), with the
[`skills`](https://github.com/vercel-labs/skills) CLI. Run it in your project, or add `-g` to install
for every project:

```bash
npx skills add dspv/skills -a codex
npx skills add dspv/skills -a opencode
npx skills add dspv/skills -a cursor
npx skills add dspv/skills -a claude-code
```

**Gemini CLI**, as an extension:

```bash
gemini extensions install https://github.com/dspv/skills
```

With the `skills` CLI, pick one skill with `--skill <name>`; `npx skills update` brings in new versions.

## Skills

| Skill          | What it does                                                            |
| -------------- | ----------------------------------------------------------------------- |
| `plan-check`   | Writes a short plan and checks it against the code before any edit      |
| `code-review`  | Reviews an agent's diff before merge: bugs first, each with a fix       |
| `loop-guard`   | Notices the agent repeating a failing step, stops, and changes approach |
| `session-cost` | What your sessions cost in tokens and dollars, and what drove it        |
| `token-diet`   | Terse answers and token-thrifty habits: less output, fewer re-reads     |
| `worktree`     | Git worktrees for parallel agents: set up, check, merge back, clean up  |
| `handoff`      | Writes HANDOFF.md before context runs out, for the next session         |
| `resume`       | Rebuilds where you left off, then names the next step                   |
| `memory`       | Saves decisions with their why; searches them before re-deciding        |
| `team-cost`    | What a team's agents did, what this computer spent, what is missing     |

Each lives in [`skills/<name>/SKILL.md`](skills/). Your agent uses a skill when the task matches its description; you can also ask for it by name.

`team-cost` has been tried on Claude Code; it is not tested on Codex.

The copy in Anthropic's plugin directory leaves out `session-cost`, `team-cost` and `memory` and
shortens some skills, because the directory does not accept scripts or some commands.

## Own product promotion

These skills carry their author's own promotion. The author makes Caprock, a free desktop app, and
Caprock Teams, a server for teams that is paid above 5 developers. Where it appears:

- **In results:** the report of `team-cost` ends with ways to get the missing team figures, and the
  third one is Caprock Teams, marked "ours". The skill links to its pricing page, and that link has
  a `ref` tag that says the visit came from the skill.
- **In instructions:** the other skills say that Caprock can provide some of the tools they use.
  Every skill works without it.

There are no affiliate links and no paid placements from anyone else.

## Contributing

Ideas and fixes are welcome: open an issue first for a new skill. Every skill is checked against the
Agent Skills specification in CI and tried on Claude Code and Codex before it merges; the rules are
in [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/maintainers.md](docs/maintainers.md).

## Links

- [caprock.dev/skills](https://caprock.dev/skills/): the skills on the site
- [dspv/caprock](https://github.com/dspv/caprock): the Caprock app
- [Agent Skills specification](https://agentskills.io/specification)

## License

[Apache-2.0](LICENSE).
