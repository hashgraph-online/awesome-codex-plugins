# Zagrosi Forge

[![Release](https://img.shields.io/github/v/release/zagrosi-code/zagrosi-forge)](docs/releases.md)
[![Validate](https://github.com/zagrosi-code/zagrosi-forge/actions/workflows/validate.yml/badge.svg)](https://github.com/zagrosi-code/zagrosi-forge/actions/workflows/validate.yml)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

<p>
<picture>
  <source media="(max-width: 600px)" srcset="assets/readme-hero-mobile.svg" />
  <img src="assets/readme-hero.svg" alt="Forge turns briefs into reviewed plans and tested code, in Codex and Claude Code." width="100%" />
</picture>
</p>

Forge is a Claude Code and Codex plugin that takes a task from brief to tested,
reviewed change.

- **Plans first:** requirements, owned files and proving tests; [examples](skills/zagrosi-forge/references/examples.md) settle ambiguity.
- **Builds test-first**, with sealed tests and a mutation gate; another session or host resumes it from disk.
- **Behavior-preserving cleanup:** passing checks run before the edit and replay unchanged after.
- **Optional second opinions:** Codex, Claude or Gemini review one packet; one agent writes.

[Evaluations](examples/evals/README.md#session-break-protocol) include
runs where Forge lost. Skip Forge for one-line fixes.

[Install](#install) · [Use](#use) · [Multiple models](#multiple-models) · [Privacy](#privacy-and-data) · [Contribute](#contribute)

## Install

Requires Python 3.11+; Windows uses `python` or `py -3` for `python3`.
Install the plugin, then restart; skill-only installs like `npx skills add`
lack the helper the skills run.

### Claude Code

```bash
claude plugin marketplace add zagrosi-code/zagrosi-forge
claude plugin install zagrosi-forge@zagrosi
```

Update with `claude plugin marketplace update zagrosi`, then
`claude plugin update zagrosi-forge@zagrosi`.

### Codex

```bash
codex plugin marketplace add zagrosi-code/zagrosi-forge
codex plugin add zagrosi-forge@zagrosi
```

<details>
<summary>Install or develop from a local checkout</summary>

```bash
git clone https://github.com/zagrosi-code/zagrosi-forge.git
cd zagrosi-forge
```

One Claude Code session:

```bash
claude --plugin-dir "/absolute/path/to/zagrosi-forge"
```

Codex:

```bash
python3 scripts/zagrosi_skills.py install --pretty
# Update:
git pull --ff-only
python3 scripts/zagrosi_skills.py update-check --pretty
python3 scripts/zagrosi_skills.py self-update --pretty
```

</details>

## Use

Describe the task; optionally request `standard`, `deep` or, for small changes,
[Direct](skills/zagrosi-implement/references/direct.md).
Try the [first task](examples/first-task/README.md).

**Claude Code**

```text
/zagrosi-forge:zagrosi-forge Add this feature and finish verification.
/zagrosi-forge:zagrosi-cleanup Simplify this subsystem while preserving behavior.
/zagrosi-forge:zagrosi-usertest User-test this app.
/zagrosi-forge:zagrosi-debug Debug this failing test.
```

**Codex**

```text
Use $zagrosi-forge:zagrosi-forge to add this feature and finish verification.
Use $zagrosi-forge:zagrosi-cleanup to simplify this subsystem while preserving behavior.
Use $zagrosi-forge:zagrosi-usertest to user-test this app.
Use $zagrosi-forge:zagrosi-debug to debug this failing test.
```

The router picks the phases (`zagrosi-project`, `zagrosi-plan`, `zagrosi-implement`);
planning-only requests stop at the plan. Optional
[verification allowances](skills/zagrosi-implement/references/verification.md) cap check time.

## Multiple models

Ask for independent Codex, Claude or Gemini reviews:

```text
Implement this feature with independent Codex and Claude reviews. Keep one writer.
```

Forge uses each CLI's login and default model, or one you name; missing
access is reported, never silently replaced. See [provider setup](skills/zagrosi-forge/references/providers.md).
Check CLIs (`{plugin_root}` holds `scripts/zagrosi_skills.py`; `--check-auth` adds login status):

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" provider-status --check-cli --pretty
```

## Teams

Commit `.forge/team.json` to share plans and reserve work across clones and
hosts ([setup](docs/collaboration.md)). [Section groups](docs/section-groups.md)
hand a verified PR to another worktree; [delivery status](docs/delivery.md) tracks
stacked PRs, checks and deployment ([example](examples/release-handoff/README.md));
[build reports](docs/build-measurements.md) show verification time.

## Workflows

<p>
<picture>
  <source media="(max-width: 600px)" srcset="assets/readme-workflow-mobile.svg" />
  <img src="assets/readme-workflow.svg" alt="Project splits a brief into specs, Plan writes a contract, Implement tests, reviews and records each section." width="100%" />
</picture>
</p>

| Workflow | Output |
|---|---|
| Project | `project-manifest.md` and child `spec.md` files |
| Plan | `sections/index.md` and ordered sections with tests, evidence, risks and review |
| Implement | Code, tests, section records, [review map](skills/zagrosi-implement/references/review-map.md) |
| Cleanup | Simpler code, preserved behavior and regression evidence |
| User test | Task outcomes and findings |
| Debug | Root cause and tested fix |

| Depth | Use |
|---|---|
| `lean` (default) | Focused checks, minimum artifacts |
| `standard` | Wider research, traceability or coordination |
| `deep` | High-risk or architecture-heavy work |

Depth changes research and review, never acceptance or verification. See
[plan format](skills/zagrosi-plan/references/plan-format.md),
[depth standards](skills/zagrosi-plan/references/depth-standards.md) and
[example briefs](examples/gallery/README.md).

### Resume and compatibility

Resume in either host; changed code or contracts need fresh verification. Run
helpers from the target project:

```bash
cd "/absolute/path/to/target project"
python3 "{plugin_root}/scripts/zagrosi_skills.py" status --path "/absolute/path/to/planning/01-auth" --pretty
python3 "{plugin_root}/scripts/zagrosi_skills.py" next-section --planning-dir "/absolute/path/to/planning/01-auth" --target-dir "/absolute/path/to/target project" --pretty
```

Older artifacts and aliases still load.
[Detached execution](skills/zagrosi-implement/references/detached-frozen.md) needs
Darwin/arm64 and APFS for privileged handoff.

## Engineering

The [engineering standard](skills/zagrosi-implement/references/engineering.md)
follows [Ponytail](https://github.com/DietrichGebert/ponytail): trace callers, reuse
code, prefer direct flow. [Preservation checks](skills/zagrosi-implement/references/compatibility.md)
gate completion but cannot prove coverage. Runtime sources are
hash-checked; writes are locked and atomic.

[Historical results](https://github.com/zagrosi-code/zagrosi-forge/blob/557c5be148189b659e6f146095a9328ed50e8728/examples/evals/coding/behavior-contract-results-2026-10-02.md)
keep failures.

## Privacy and data

Forge has no telemetry, accounts or servers; its helper is a standard-library
Python script on your machine.

- **Local:** plans and records stay in your planning directory and `.git`; Forge
  runs your checks and Git. `capability-inventory` reports user-level Codex and
  Claude Code settings, redacted.
- **Teams (opt-in):** after you join, Forge commands fetch `refs/heads/forge/team`
  from your remote, and team updates push [what teammates see](docs/collaboration.md#what-teammates-see).
- **Reviews (opt-in):** `provider-review` sends a packet of at most 256 KiB (skills
  forbid credentials in it) to `codex`, `claude` or `gemini` under your login, with
  tools, MCP and extensions off, or to any `--adapter` program you choose,
  unrestricted. Provider terms apply.
- **Permissions:** skills pre-approve only `status`, `next-section` and `team status`,
  which never push, run checks or call models; other commands keep your host's prompt.
- **Install:** the Codex installer writes under `CODEX_HOME` (default `~/.codex`);
  `release-check --run-tests` may download pytest through `uv`.

Support: [GitHub issues](https://github.com/zagrosi-code/zagrosi-forge/issues).

## Contribute

Runtime/test edits: run `python3 tools/update_runtime_manifest.py`.
Package membership changes: stage intended files, then run
`python3 tools/update_package_manifest.py`.

```bash
python3 tools/update_runtime_manifest.py --check
python3 tools/update_package_manifest.py --check
npm ci --prefix tools
uv run --with pytest python -m pytest
python3 scripts/zagrosi_skills.py doctor --plugin-root . --strict --pretty
python3 scripts/zagrosi_skills.py release-check --plugin-root . --pretty
plugin-scanner verify .
claude plugin validate . --strict
```

[MIT License](LICENSE) · [Attribution](NOTICE.md)
