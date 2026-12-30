# nicodeen

[![Release](https://img.shields.io/github/v/release/zagrosi-code/nicodeen)](docs/releases.md)
[![Validate](https://github.com/zagrosi-code/nicodeen/actions/workflows/validate.yml/badge.svg)](https://github.com/zagrosi-code/nicodeen/actions/workflows/validate.yml)
[![npm](https://img.shields.io/npm/v/nicodeen)](https://www.npmjs.com/package/nicodeen)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

<p>
<picture>
  <source media="(max-width: 600px)" srcset="assets/readme-hero-mobile.svg" />
  <img src="assets/readme-hero.svg" alt="nicodeen: lowercase pixel wordmark whose cursor is a lit cigarette. Highly habit-forming. Codex, Claude Code, Gemini CLI, OpenCode and more." width="100%" />
</picture>
</p>

**Highly habit-forming.** nicodeen takes a task from brief to tested, reviewed change.
Run it in Codex, Claude Code or [eight other coding CLIs](docs/provider-workflows.md).

- **Plans first:** requirements, owned files and proving tests; [examples](skills/nicodeen/references/examples.md) settle ambiguity.
- **Builds test-first** with sealed tests, a mutation gate and [attestations](docs/attestations.md); any session or host resumes it from disk.
- **Behavior-preserving cleanup:** passing checks run before edits and replay unchanged after.
- **Optional second opinions:** Send one review packet to the models you choose.

## What it looks like

**A fix that passes every test**, 4 starter and 21 sealed: `return value.strip()`.
A [first-task](examples/first-task/README.md) run's fresh review still caught that
`isinstance` trusts `__class__`: `normalize(Mock(spec=str))` returned a Mock
instead of raising.

**After nicodeen,** the sealed tests (written before the build, hidden from the builder) pass:

> **Proof map:** 100% proven · 2 proven · 0 weak · 0 unproven of 2 changed code lines · 0 surviving mutants. Coverage: captured.

[Evaluations](examples/evals/README.md#session-break-protocol) include
runs where it lost. Skip it for one-line fixes.

[Install](#install) · [Guides](https://zagrosi-code-nicodeen.docs7.io/) · [Use](#use) · [Multiple models](#multiple-models) · [Privacy](#privacy-and-data) · [Contribute](#contribute)

## Install

Requires Python 3.11+; Windows uses `python` or `py -3` for `python3`.
Install the plugin, then restart. `npm install` only downloads it; skill-only
installs like `npx skills add` lack the helper the skills run.

On macOS, [enable automatic updates](docs/automatic-updates.md) with one prompt.

### Claude Code

```bash
claude plugin marketplace add zagrosi-code/nicodeen
claude plugin install nicodeen@zagrosi
```

Update with `claude plugin marketplace update zagrosi`, then
`claude plugin update nicodeen@zagrosi`.

### Codex

```bash
codex plugin marketplace add zagrosi-code/nicodeen
codex plugin add nicodeen@zagrosi
```

### Coming from Forge?

`zagrosi-forge@zagrosi` is now `nicodeen@zagrosi`. [Upgrading](docs/upgrading.md)
has a prompt to paste into Claude Code or Codex, and the commands it runs.
Forge-era `.forge/`, `FORGE_META` and `forge-progress.json` still load; new runs
write `.nicodeen/`, `NICODEEN_META` and `nicodeen-progress.json`.
[`team migrate`](docs/collaboration.md) moves a team board one way after every
clone upgrades.

<details>
<summary>Install or develop from a local checkout</summary>

```bash
git clone https://github.com/zagrosi-code/nicodeen.git
cd nicodeen
```

Claude Code:

```bash
claude --plugin-dir "/absolute/path/to/nicodeen"
```

Codex:

```bash
python3 scripts/zagrosi_skills.py install --pretty
git pull --ff-only && python3 scripts/zagrosi_skills.py self-update --pretty
```

</details>

## Use

Describe the task; optionally request `standard`, `deep` or, for small changes,
[Direct](skills/implement/references/direct.md).
Try the [first task](examples/first-task/README.md).

**Claude Code**

```text
/nicodeen:help How do I check this change?
/nicodeen:review Review this diff.
/nicodeen:nicodeen Add this feature and finish verification.
/nicodeen:cleanup Simplify this subsystem while preserving behavior.
/nicodeen:usertest User-test this app.
/nicodeen:debug Debug this failing test.
```

**Codex** uses `$nicodeen:<skill>`:

```text
Use $nicodeen:nicodeen to add this feature and finish verification.
```

The router picks phases (`/nicodeen:project`, `/nicodeen:plan`, `/nicodeen:implement`);
planning-only requests stop at the plan. [Review walkthrough](docs/change-review.md).

## Multiple models

Ask for independent reviews:

```text
Implement this feature with independent Codex and Claude reviews. Keep one writer.
```

Choose a native CLI, hosted API or local Ollama model. See [provider setup](skills/nicodeen/references/providers.md).

## Teams

Commit `.nicodeen/team.json` to share plans and reserve work across clones and
hosts ([setup](docs/collaboration.md)). [Section groups](docs/section-groups.md)
hand verified PRs to other worktrees; [delivery status](docs/delivery.md) tracks
stacked PRs and deployment; [`why`](docs/intent-blame.md) traces requirements.

## Workflows

<p>
<picture>
  <source media="(max-width: 600px)" srcset="assets/readme-workflow-mobile.svg" />
  <img src="assets/readme-workflow.svg" alt="Five phases, one row each: project, plan, implement, usertest, cleanup." width="100%" />
</picture>
</p>

Start at any phase:

- `project`: brief → specs (`project-manifest.md`, one `spec.md` each), [ledger](docs/project-ledger.md)
- `plan`: spec → contract (`sections/index.md`, ordered tested sections)
- `implement`: contract → code, tests, section records, [review map](skills/implement/references/review-map.md), [review packet](docs/review-packet.md)
- `usertest` (standard and deep): task outcomes and findings
- `cleanup`: code → less code, behavior preserved

`debug` stands apart: root cause, tested fix.

Same flow, any depth: `lean` (default) keeps checks focused, `standard` widens research
and coordination, `deep` suits high-risk work; acceptance and verification never change. See
[depth standards](skills/plan/references/depth-standards.md) and
[example briefs](examples/gallery/README.md).

### Resume and compatibility

Resume with `status` or `next-section`; changed code or contracts
need fresh verification.

[Detached execution](skills/implement/references/detached-frozen.md) needs
Darwin/arm64 and APFS for privileged handoff.

## Engineering

The [engineering standard](skills/implement/references/engineering.md)
follows [Ponytail](https://github.com/DietrichGebert/ponytail): trace callers, reuse
code, prefer direct flow. [Preservation checks](skills/implement/references/compatibility.md)
gate completion but cannot prove coverage. Runtime sources are
hash-checked; writes are locked and atomic.

## Privacy and data

nicodeen has no telemetry, accounts or servers; its helper is a standard-library
Python script on your machine.

- **Local:** plans and records stay in your planning directory and `.git`; nicodeen
  runs your checks and Git. `capability-inventory` reports user-level Codex and
  Claude Code settings, redacted.
- **Teams (opt-in):** after you join, nicodeen commands fetch `refs/heads/nicodeen/team`
  (Forge-era boards: `refs/heads/forge/team`) from your remote, and team updates push [what teammates see](docs/collaboration.md#what-teammates-see).
- **Reviews (opt-in):** `provider-review` sends up to 256 KiB to your selected CLI
  or model server for a tool-free review. Custom `--adapter` programs run with
  your account permissions. Exclude credentials from packets. Provider terms apply.
- **Permissions:** skills pre-approve only `status`, `next-section` and `team status`,
  which never push, run checks or call models; other commands keep your host's prompt.
- **Install:** the Codex installer writes under `CODEX_HOME` (default `~/.codex`);
  `release-check --run-tests` (checkouts only) may download pytest through `uv`.

Support: [GitHub issues](https://github.com/zagrosi-code/nicodeen/issues).

## Contribute

See [AGENTS.md](AGENTS.md).

[MIT License](LICENSE) · [Attribution](NOTICE.md)

PARODY WARNING: highly habit-forming. Contains code, not tobacco.

nicodeen is parody branding for a software plugin. It is not affiliated with, and does not sell or promote, tobacco or nicotine products.
