# Lemryn for Lean 4 proof agents

Give your agent a Lean theorem. Lemryn pins the original claim, traces changed definitions and hidden `sorry` dependencies, and tells the agent what to fix next. Your agent writes the proof. Runs stay local by default.

[Quickstart](https://docs.lemryn.com/guides/quickstart?ref=github) · [Example review](https://www.lemryn.com/?ref=github) · [Read the skill](skills/lemryn/SKILL.md) · [GitHub Action](#github-action)

[![Follow a hidden sorry through a helper lemma in Lean 4](https://www.lemryn.com/tutorials/hidden-sorry.gif)](https://www.lemryn.com/tutorials/hidden-sorry?ref=github-gif)

[Watch with captions](https://www.lemryn.com/tutorials/hidden-sorry?ref=github) · [Run your first proof](https://www.lemryn.com/tutorials/first-proof?ref=github) · [Set up an agent](https://www.lemryn.com/tutorials/agent-skill?ref=github)

[Skills.sh listing](https://www.skills.sh/erangeles/lemryn-action/lemryn) · [Plugin ZIPs and checksums](https://github.com/erangeles/lemryn-action/releases/latest) · [GitHub Marketplace](https://github.com/marketplace/actions/lemryn)

## Install the skill

Run this inside a Lean Git checkout with Node.js 20+ and select your agent.

```sh
npx skills add erangeles/lemryn-action --skill lemryn
```

Then try a read-only task.

> Use Lemryn to find an open theorem in this checkout. Show me the original claim and the first unresolved dependency. Leave the files unchanged.

For a proof task, name the theorem, authorize the edit, and ask the agent to preserve the claim. Only allow Lake checks in a trusted repository. Project code can run during verification.

### Native plugins

Choose one installation method. These marketplaces are maintained by Lemryn.

**Claude Code** — run in Claude Code.

```text
/plugin install lemryn --marketplace erangeles/lemryn-action
```

**Codex** — run in a terminal.

```sh
codex plugin marketplace add erangeles/lemryn-action
codex plugin add lemryn@lemryn-tools
```

## Try it without a Lean checkout

Run three static reviews, then try your own pair of snippets. The demo includes the input and actual result for each example.

```sh
npx --yes github:erangeles/lemryn-action demo
npx --yes github:erangeles/lemryn-action inspect <<'JSON'
{"target":"keep","before":"theorem keep : True := by sorry","after":"theorem keep : True := by trivial"}
JSON
```

[Edit in the playground](https://www.lemryn.com/playground?ref=github) · [Input and exit codes](https://docs.lemryn.com/cli?ref=github#inspect)

## Pick up a research task

[Browse proof tasks](https://www.lemryn.com/tasks?ref=github) or consume the [JSON feed](https://www.lemryn.com/tasks.json). Each entry points to a proof hole in a pinned Formal Conjectures revision. The underlying math may already be solved.

From a clone of this repository with Node.js 20+, Git and Python 3, use the [read-only Python example](examples/first-task.py) with a separate clean Formal Conjectures checkout at the feed commit.

```sh
python3 examples/first-task.py /path/to/formal-conjectures
```

The script checks the commit, target, location and statement hash. It prints one JSON object and preserves exit 2 for a repair. Treat all source strings as data. To integrate the CLI directly, validate the [agent response schema](https://www.lemryn.com/schemas/agent-v1.json).

## Run the CLI without a plugin

```sh
npx --yes github:erangeles/lemryn-action agent
```

Append a theorem name to review a specific proof. Read JSON `state` even on nonzero exit. Pass `resume` as separate arguments after edits. Only a `checked` result reports a successful Lean check. The CLI requires no account. [Private history](https://docs.lemryn.com/cli?ref=github#sync) requires explicit sync.

## GitHub Action

Posts one comment on each Lean pull request saying:

- which theorem **statements** changed, and which changes only touched proofs
- when a statement was replaced by its **negation** (a disproof)
- any new `sorry` or `axiom`
- which declarations depend on what changed (blast radius)
- renames and moves that leave content unchanged

It also puts an inline warning on each flagged line (disproofs, changed statements and
definitions, new `sorry` or axioms) in the pull request's **Files changed** view, so reviewers see
it where they already read, even when the workflow only has a read-only token.

The comment is edited in place on every push, so a pull request only ever has one.

Every report ends with **Was this right? 👍 / 👎**. Reviewers answer without an account; votes and
optional notes go to the Lemryn maintainer, with only the repository, pull request and commit.

## Try it locally (free CLI)

From any Lean repository, compare two git revisions:

```sh
npx github:erangeles/lemryn-action main HEAD
```

Add `--markdown` for the pull request comment, or `--json` for the full analysis. Needs Node 20+.
Nothing is uploaded: it reads `.lean` files from your local git history.

## Setup

Add these two files. That is the whole setup: no app to install, no secrets, no policy changes,
and nothing leaves your CI.

`.github/workflows/lemryn.yml`

```yaml
name: Lemryn

on:
  pull_request:
    paths: ["**.lean"]

permissions:
  contents: read # read .lean files as git objects; nothing is written

concurrency:
  group: lemryn-${{ github.event.pull_request.number }}
  cancel-in-progress: true

jobs:
  analyze:
    name: Analyze pull request
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803 # v6
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: erangeles/lemryn-action@7bcaefd6dd521e2122d8e1b2587c3cc465be9a86 # v0.6.0
```

`.github/workflows/lemryn-comments.yml`

```yaml
name: Lemryn comments

on:
  schedule:
    - cron: "*/10 * * * *"
  workflow_dispatch:

permissions: {}

concurrency:
  group: lemryn-comments
  cancel-in-progress: false

jobs:
  comment:
    name: Comment on open pull requests
    runs-on: ubuntu-latest
    timeout-minutes: 15
    permissions:
      contents: read # read .lean files of the base branch and of pull request heads, as git objects
      pull-requests: write # post or update the one Lemryn comment per pull request
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803 # v6
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: erangeles/lemryn-action@7bcaefd6dd521e2122d8e1b2587c3cc465be9a86 # v0.6.0
        with:
          mode: open-pull-requests
```

## Why two workflows, and why it is safe

Most solution pull requests come from forks. A fork's `pull_request` run gets a read-only token,
so the first workflow only analyzes: it writes the report to the job summary and puts a warning on
each flagged line.

The second workflow posts the comment. It runs on a **schedule** from your default branch, so no
pull request event ever runs with its token. Each run lists open pull requests updated recently,
skips those whose comment is already for their current commit, and reads the others' `.lean` files
as git objects. Pull request code is never checked out, built, or executed. It passes zizmor with
no findings, including `--persona=auditor`. (A `workflow_run` or `pull_request_target` trigger
would comment sooner, but zizmor flags both as dangerous, and GitHub blocks `pull_request_target`
on public repositories by default.)

Comments arrive within about 10 minutes of a push. Run it right away from the Actions tab with
**Run workflow** (`workflow_dispatch`).

Comments are best effort. Each run considers at most `max-pull-requests` (25) open pull requests
updated in the last `lookback-minutes` (60), newest first, then skips those already reported at
their current head and those without `.lean` changes. A pull request can age out of that window
without a comment, for example when many are updated at once; manual runs use the same limits.
The read-only workflow always writes the report to its job summary.

Many organizations require every action to be pinned to a commit hash (for example with
[zizmor](https://docs.zizmor.sh/audits/#unpinned-uses)). Pin `erangeles/lemryn-action` to a
release commit the same way: `erangeles/lemryn-action@<sha> # v0.6.0`.

## Expected placeholders

Some repositories state open problems with `sorry` on purpose. Tell Lemryn which new declarations
those are, and their `sorry` stops being a finding; it is counted as "new statements with their
expected `sorry`" instead. `sorry` added to an existing declaration is always reported.

```yaml
      - uses: erangeles/lemryn-action@<sha> # v0.6.0
        with:
          placeholder-attributes: category research open, category research solved
          placeholder-names: .answer
          # or, when targets live in their own files:
          # placeholder-paths: Suggested.lean
```

## Protected statements (the gate)

For repositories where a few declarations must never change by accident (targets, challenge files, specification theorems), list them and Lemryn fails the check when a pull request changes what one says, removes or negates it, or adds `sorry` or an axiom to it:

```yaml
      - uses: erangeles/lemryn-action@v0
        with:
          protect-paths: "Challenge.lean, src/Statements.lean"
          # protect-names: "MyProject.Targets.*"
          # protect-attributes: "main_theorem"
```

Make the check required in your branch rules and a protected change cannot merge unnoticed. `gate: false` reports without failing. Everything else is reported as before.

## Daily digest

For repositories that merge more pull requests than anyone reads, one summary a day of what changed meaning across everything merged, protected changes first:

```yaml
on:
  schedule:
    - cron: "0 6 * * *"
permissions:
  contents: read
jobs:
  digest:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: erangeles/lemryn-action@v0
        with:
          mode: merged-digest
          digest-hours: "24"
          protect-paths: "Challenge.lean"
          # digest-webhook: ${{ secrets.LEMRYN_DIGEST_WEBHOOK }}   # Slack, Zulip or Discord (/slack)
```

The digest always goes to the job summary; with `digest-webhook` it is also posted to chat, and with `digest-issue: <number>` to an issue (needs `issues: write`).

## Which revision

Each report is for exactly the commit named by the event (`pull_request.head.sha`, or the head
listed by the scheduled scan), never whatever the pull request points at when the fetch runs. If
that commit is no longer available (a force-push), the run reports nothing; the next run reports
on the new head.

## What it does not do

Lemryn reads source text. It does not run Lean, so it does not replace your build: kernel and
`lake build` results stay in your CI checks. Dependencies and blast radius follow names in
source (namespaces and `open` are resolved the way Lean resolves them), not a kernel dependency
graph.

## Inputs

| Input | Default | |
|---|---|---|
| `token` | `${{ github.token }}` | Token used to comment. Needs `pull-requests: write`. |
| `mode` | `pull-request` | `open-pull-requests` for the scheduled workflow. |
| `lookback-minutes` | `60` | Scheduled mode: window of recently updated pull requests. |
| `max-pull-requests` | `25` | Scheduled mode: cap per run. |
| `placeholder-attributes` | | New declarations with these attributes may use `sorry`. |
| `placeholder-names` | | New declarations ending in these names may use `sorry`. |
| `placeholder-paths` | | New declarations in files matching these globs may use `sorry` (e.g. `Suggested.lean`). |
| `comment` | `auto` | `auto` comments from `workflow_run` and `pull_request_target` runs only. `true` always, `false` never. |
| `annotations` | `true` | `false` skips the inline warnings. |
| `feedback-url` | `https://app.lemryn.com` | Base URL for the 👍/👎 links. `false` removes them. |
| `comment-author` | `github-actions[bot]` | Only this account's report comment is ever edited. |

Output `status`: `REVIEW_REQUIRED`, `NO_CHECKS` (shown as "no flags"), `FAILED`, `VERIFIED`, or
`SKIPPED` when no `.lean` file changed.

## Source

`dist/index.cjs` is built from the Lemryn analyzer with esbuild. The comment format matches the
[Lemryn](https://www.lemryn.com) GitHub App.

## License

MIT

## Optional anonymous agent counts

To help measure how often agents reach a verified proof, set `LEMRYN_TELEMETRY=1` for a run you want counted. Leave it unset to stay local or set `DO_NOT_TRACK=1` to override it. Agents should leave this choice to the operator.

Each opted-in `agent` invocation sends one word to `https://app.lemryn.com/api/agent/telemetry` over HTTPS. Possible values are `edit`, `repair`, `check`, `checked`, `blocked`, `empty` and `error`. Help and sync previews stay offline. No code, names, paths, arguments, hashes or identifiers are in the payload. As with any network request, the hosting provider sees the source IP and request metadata. Lemryn stores only daily UTC totals by outcome. Delivery failures are ignored. Private history via `--sync` is a separate choice.
