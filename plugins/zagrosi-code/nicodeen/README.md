# nicodeen: Claude Code and Codex plugin for TDD and spec-driven development

[![Release](https://img.shields.io/github/v/release/zagrosi-code/nicodeen?style=flat-square&labelColor=14171a&color=e2571e)](docs/releases.md)
[![Validate](https://img.shields.io/github/actions/workflow/status/zagrosi-code/nicodeen/validate.yml?branch=main&label=validate&style=flat-square&labelColor=14171a)](https://github.com/zagrosi-code/nicodeen/actions/workflows/validate.yml)
[![npm](https://img.shields.io/npm/v/nicodeen?style=flat-square&labelColor=14171a&color=545b61)](https://www.npmjs.com/package/nicodeen)
[![License](https://img.shields.io/badge/license-MIT-545b61?style=flat-square&labelColor=14171a)](LICENSE)

<p><a href="https://nicodeen.zagrosi.com"><picture>
  <source type="image/avif" media="(prefers-reduced-motion:no-preference) and (max-width:600px) and (prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/zagrosi-code/nicodeen/b39faef801cb/hero-phone-dark.avif">
  <source type="image/avif" media="(prefers-reduced-motion:no-preference) and (max-width:600px)" srcset="https://raw.githubusercontent.com/zagrosi-code/nicodeen/b39faef801cb/hero-phone-light.avif">
  <source type="image/avif" media="(prefers-reduced-motion:no-preference) and (prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/zagrosi-code/nicodeen/b39faef801cb/hero-dark.avif">
  <source type="image/avif" media="(prefers-reduced-motion:no-preference)" srcset="https://raw.githubusercontent.com/zagrosi-code/nicodeen/b39faef801cb/hero-light.avif">
  <source media="(max-width:600px) and (prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/zagrosi-code/nicodeen/b39faef801cb/hero-phone-dark.webp">
  <source media="(max-width:600px)" srcset="https://raw.githubusercontent.com/zagrosi-code/nicodeen/b39faef801cb/hero-phone-light.webp">
  <source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/zagrosi-code/nicodeen/b39faef801cb/hero-dark.webp">
  <img src="assets/readme-hero.png" alt="Put a sentence in. Get a tested change out. The nicodeen machine turns a typed request into a stamped pack." width="100%">
</picture></a></p>

**Highly habit-forming.** Say “use nicodeen to build …” and it writes the tests before the code, then has a second
agent try to break it. Free and open source, for Claude Code, Codex and
[eight other coding CLIs](docs/provider-workflows.md).

[Website](https://nicodeen.zagrosi.com) · [Install](#install) · [Guides](https://zagrosi-code-nicodeen.docs7.io/) · [Prompts](https://zagrosi-code-nicodeen.docs7.io/prompts) · [For agents](#for-agents)

## Say what you need

| Use nicodeen to… | You get | Skill |
|---|---|---|
| add CSV export to reports | A plan, tests first, code, a fresh review | [`nicodeen`](https://zagrosi-code-nicodeen.docs7.io/build) |
| keep building overnight | One page: results and questions | [`nicodeen`](https://zagrosi-code-nicodeen.docs7.io/overnight) |
| find why this test fails | The cause, reproduced, before any fix | [`debug`](https://zagrosi-code-nicodeen.docs7.io/debug) |
| review this pull request | What breaks, and which caller | [`review`](https://zagrosi-code-nicodeen.docs7.io/review) |
| write my cart's missing tests | The unguarded lines, then their tests | [`write-tests`](https://zagrosi-code-nicodeen.docs7.io/write-tests) |
| undo your last turn | Your files back, once undo is on | [`undo`](https://zagrosi-code-nicodeen.docs7.io/undo) |
| keep agents from losing my files | Risky commands refused, each turn saved | [`guardrails`](https://zagrosi-code-nicodeen.docs7.io/guardrails) |
| try this app as a customer | Where people get stuck; bugs fixed | [`user-testing`](https://zagrosi-code-nicodeen.docs7.io/user-testing) |
| check this app before launch | Every way in, tried as a stranger | [`security-check`](https://zagrosi-code-nicodeen.docs7.io/security-check) |
| upgrade Next.js | Tested steps; new packages checked | [`packages`](https://zagrosi-code-nicodeen.docs7.io/packages) |
| design our landing page | A page with a story, checked in a browser | [`design`](https://zagrosi-code-nicodeen.docs7.io/design) |
| clean up the last change | Less code, same behavior | [`cleanup`](https://zagrosi-code-nicodeen.docs7.io/cleanup) |
| build issue 42 | Its pull request, or all open ones sorted | [`issues`](https://zagrosi-code-nicodeen.docs7.io/issues) |
| make this codebase easy for agents | What hides code from searches, fixed | [`agent-ready`](https://zagrosi-code-nicodeen.docs7.io/agent-ready) |
| get this branch ready for review | Honest description, conflicts settled, comments answered | [`pull-request`](https://zagrosi-code-nicodeen.docs7.io/pull-request) |
| take over this codebase | What it does, tied to tests | [`adopt`](https://zagrosi-code-nicodeen.docs7.io/adopt) |
| explain this change | Plain words, and the lines proving them | [`explain-code`](https://zagrosi-code-nicodeen.docs7.io/explain-code) |
| check CLAUDE.md matches the code | False commands, paths and rules, corrected | [`agents-md`](https://zagrosi-code-nicodeen.docs7.io/agents-md) |
| build this plan with four agents | Parts in parallel, checked, merged | [`implement`](https://zagrosi-code-nicodeen.docs7.io/parallel) |
| split this PRD into parts | Ordered specs tracing every requirement | [`project`](https://zagrosi-code-nicodeen.docs7.io/large-projects) |
| carry on where we left off | The saved plan, in any session | [`nicodeen`](https://zagrosi-code-nicodeen.docs7.io/resume) |

Or type `/nicodeen:review` in Claude Code, `$nicodeen:review` in Codex.

## Install

Tell your agent:

```text
Read https://zagrosi-code-nicodeen.docs7.io/agents.md and install nicodeen for me.
```

Or run these, then start a fresh session (Python 3.11+).

```bash
# Claude Code 2.1.292 or newer
claude plugin install nicodeen --marketplace zagrosi-code/nicodeen
```

```bash
# Codex
codex plugin marketplace add zagrosi-code/nicodeen
codex plugin add nicodeen@zagrosi
```

```bash
# Gemini CLI
gemini extensions install https://github.com/zagrosi-code/nicodeen
gemini --include-directories ~/.gemini/extensions/nicodeen
```

VS Code, Cursor, Copilot, Windows and more:
[where it works](https://zagrosi-code-nicodeen.docs7.io/where-it-works), or
`npx skills add zagrosi-code/nicodeen`. [Updates](https://zagrosi-code-nicodeen.docs7.io/update).
[Coming from Forge?](docs/upgrading.md)

## How it works

[A real run](tests/fixtures/readme_first_task) of the [first task](examples/first-task/README.md), trimming a label: ten
minutes, at `standard` depth with [sealed tests](https://zagrosi-code-nicodeen.docs7.io/verification).

<p><picture>
  <source media="(max-width:600px) and (prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/zagrosi-code/nicodeen/b39faef801cb/run-phone-dark.webp">
  <source media="(max-width:600px)" srcset="https://raw.githubusercontent.com/zagrosi-code/nicodeen/b39faef801cb/run-phone-light.webp">
  <source media="(prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/zagrosi-code/nicodeen/b39faef801cb/run-dark.webp">
  <img src="assets/readme-run.png" alt="The six steps: Brief, Plan, Tests, Build, Review, Proof." width="100%">
</picture></p>

It plans before it types: what must be true, which files it may touch, which test proves it. Four tests
existed. It writes 21 more, and hides them from the builder. One line of code would pass all 25. You'd ship it.

The reviewer breaks it, with an object that only pretends to be text. That gets a test, then a second
changed line. Mistakes planted in either fail a test.

[Evaluations](examples/evals/README.md#session-break-protocol) include runs it lost. Skip it for typos.

## Ask for more

- [Sealed tests and a mutation gate](https://zagrosi-code-nicodeen.docs7.io/verification),
  [attestations](docs/attestations.md), or a [page for approvers](docs/review-packet.md).
- `standard`, `deep` or [Direct](skills/implement/references/direct.md) depth (default: `lean`).
- [Codex and Claude reviews](https://zagrosi-code-nicodeen.docs7.io/models), one writer.
- Shared plans for a team, with [one committed file](https://zagrosi-code-nicodeen.docs7.io/team).

## For agents

Read [agents.md](https://zagrosi-code-nicodeen.docs7.io/agents.md): install steps, which skill fits,
what needs your user's yes. [llms.txt](https://zagrosi-code-nicodeen.docs7.io/llms.txt) lists the guides.

## Privacy and data

No telemetry, accounts or servers: the helper is a Python script on your machine.
[Every file and network call](https://zagrosi-code-nicodeen.docs7.io/files-and-privacy).

- **Local:** plans, records and undo copies stay in your project and its `.git`.
- **Teams (opt-in):** commands fetch `refs/heads/nicodeen/team` from your
  remote, and updates push [what teammates see](docs/collaboration.md#what-teammates-see).
- **Reviews (opt-in):** `provider-review` sends up to 256 KiB to the CLI or server you
  choose. Keep credentials out.
- **Packages:** public names go to npm, PyPI and OSV.
- **Design:** `design type` loads Google Fonts; `design pictures` uses your Codex CLI.
- **Permissions:** skills pre-approve only `status`, `next-section` and `team status`:
  no pushes, checks or model calls.

[Get help](https://github.com/zagrosi-code/nicodeen/issues) · [Contribute](AGENTS.md) · [Attribution](NOTICE.md)

PARODY WARNING: highly habit-forming. Contains code, not tobacco.

nicodeen is parody branding for a software plugin. It is not affiliated with, and does not sell or promote, tobacco or nicotine products.
