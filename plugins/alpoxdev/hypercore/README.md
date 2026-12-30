# Hypercore Agent Skills

**English** | [한국어](README.ko.md)

<p align="center">
  <img src="assets/readme/hypercore-agent-skills.webp" alt="A stack of Hypercore skill files that agents read, from codebase analysis to release, with SKILL.md on the front cover" width="100%">
</p>

> A collection of skills for AI agents that can read files, with Korean-first output.

Hypercore packages 41 skills that shorten repeated work from codebase analysis to release. Each skill states its trigger, workflow, and validation gates, so it behaves with the same intent whichever CLI calls it.

- **Installation**: agents supported by the installer use `npx skills`. The Claude Code and Cursor plugins read the same skill folder.
- **Run from a file**: for an agent without a skill command, give it the path to the `SKILL.md` you want.
- **Korean-first output**: deliverables written for users are in Korean by default. The skills themselves are kept as one canonical English copy.
- **Verifiable results**: every skill leaves its result under an evidence, validation, and stop-condition contract.

Built on the [Vercel Skills](https://github.com/vercel-labs/skills) structure.

## Compatibility

The standard way to install and manage Hypercore is the remote-source convention of the [Vercel Skills CLI](https://github.com/vercel-labs/skills). Choose a runtime such as Claude Code, Codex, or Cursor with the `--agent` option of `npx skills`. If you only use Claude Code, this repository is also a marketplace, so `/plugin` installation works too ([Claude Code plugin](#claude-code-plugin-marketplace)). The root `.codex-plugin/plugin.json` is the Codex plugin manifest for the [awesome-codex-plugins](https://github.com/hashgraph-online/awesome-codex-plugins) catalog, `.claude-plugin/` holds the Claude Code plugin and marketplace manifests, and `.cursor-plugin/plugin.json` is the Cursor plugin manifest. All three point at the same `skills/`; no other mirror adapter is provided.

omp, Horon, and jcode are not in the `npx skills` agent table, so a name such as `-a omp` fails with `Invalid agents`. Install these three with `-a codex`, which writes to the same project `.agents/skills`, and prefer a project install over a global one (`-g`).

| Runtime | Install example | Notes |
|---|---|---|
| Antigravity (`agy`) | `npx skills add alpoxdev/hypercore -a antigravity-cli -g` | Global: `~/.gemini/config/skills`. Without `-g`: project `.agents/skills`. `-a antigravity` uses the same paths. Project path checked with `skills@1.12.2`, global path with `skills@1.9.0` |
| Claude Code | `npx skills add alpoxdev/hypercore -a claude-code -g` | Global: `~/.claude/skills`. Without `-g`: project `.claude/skills`. Skills are called as `/hyper-git` |
| Claude Code (plugin) | `claude plugin marketplace add alpoxdev/hypercore` → `claude plugin install hypercore@alpoxdev` | Choose this or the row above. Skills are called as `/hypercore:hyper-git` |
| Codex CLI | `npx skills add alpoxdev/hypercore -a codex -g` | Project and global installs both use the canonical `.agents/skills` path |
| Cursor | `npx skills add alpoxdev/hypercore -a cursor -g` | Standard `npx skills` target |
| Cursor (plugin) | Team marketplace: Dashboard → Plugins & MCPs → Add Marketplace → Import from Repo, then enter `https://github.com/alpoxdev/hypercore`. Local trial: copy the repository to `~/.cursor/plugins/local/hypercore`, then run Developer: Reload Window | Choose this or the row above. Team marketplaces need a Teams or Enterprise plan. The local folder must be a copy, because symlinks that point outside are skipped. Public listing in the Cursor Marketplace has a separate review |
| omp | `npx skills add alpoxdev/hypercore -a codex` | `-a omp` fails with `Invalid agents: omp`. omp reads a project `.agents/skills` install (loading of a project copy checked 2026-11-10); its user-global path is `~/.omp/agent/skills` |
| Horon | `npx skills add alpoxdev/hypercore -a codex` | Uses `-a codex` for the same reason as omp. Horon was confirmed to read the project `.agents/skills` copy (2026-11-10) |
| pi | `npx skills add alpoxdev/hypercore -a pi` | Standard `npx skills` target. Installs to project `.agents/skills` |
| jcode | `npx skills add alpoxdev/hypercore -a codex` | Same project `.agents/skills` path as omp and Horon. Loading in jcode is unverified (`not_run`) |
| Other | `npx skills add alpoxdev/hypercore` when the installer supports it; otherwise open the skill folder's `SKILL.md` directly | Running from a file needs the whole skill folder, including `rules/`, `references/`, and `assets/`. See the per-runtime tool map in [`skills/hyper/references/runtime-tool-map.md`](skills/hyper/references/runtime-tool-map.md) |

For what each skill needs to run, see the **Requires** column in the [skill catalog](#skill-catalog) or the `compatibility` field of its `SKILL.md`.

Where skills are not discovered automatically, open `skills/<name>/SKILL.md` and follow its relative links when the text tells you to. If you installed a skill folder on its own, start from the `SKILL.md` in that folder. When a skill mentions a bundled script such as `bash scripts/…`, resolve the script's full path from the installed skill folder and run it from the target project as `bash "<full script path>"`. Work that needs a browser or an independent review follows that skill's `compatibility` field and validation steps.

## Claude Code Plugin (Marketplace)

This repository provides the marketplace `alpoxdev` through `.claude-plugin/marketplace.json`. Its one plugin, `hypercore` (`.claude-plugin/plugin.json`), reads the root `skills/` as is (per the official Claude Code docs, 2026-11-09).

```bash
claude plugin marketplace add alpoxdev/hypercore
claude plugin install hypercore@alpoxdev            # user scope by default; add --scope project to pin it to a project
claude plugin details hypercore                     # confirm Skills (41)
claude plugin update hypercore@alpoxdev
claude plugin uninstall hypercore@alpoxdev
claude plugin marketplace remove alpoxdev           # removes the marketplace and its plugin
```

Inside a session, use `/plugin marketplace add alpoxdev/hypercore` and `/plugin install hypercore@alpoxdev`. After installation, call skills as `/hypercore:<skill>`; they are visible only where the plugin is enabled.

How it behaves:

- **Updates follow versions.** `plugin.json` pins `version`, so users receive a new copy only when that string changes. Automatic updates are off by default for third-party marketplaces: run `claude plugin marketplace update alpoxdev` to refresh the catalog and then `claude plugin update hypercore@alpoxdev`, or turn on auto-update under Marketplaces in `/plugin`. An update takes effect after a restart.
- **`.claude-plugin/plugin.json` is the version source.** `.codex-plugin/plugin.json` and `.cursor-plugin/plugin.json` must carry the same value (`bash scripts/check-plugin-manifests.sh` checks this), and the marketplace entry has no `version`.
- **The plugin copy includes files outside `skills/`.** The marketplace source is the repository root (`./`), so every tracked file, including `instructions/` and `scripts/` (about 13 MB as of 2026-12-29), is copied to the cache. Claude Code has no exclude list; only `skills/` is loaded as a component.

### Choose either `npx skills` or the plugin

Installing both loads each skill twice, as `/hyper-git` and `/hypercore:hyper-git`. The names do not collide, but the skill list and descriptions take twice the context (the plugin alone was measured at about 4.1k always-loaded tokens), and two update paths can drift to different versions.

| Situation | Recommended |
|---|---|
| You only use Claude Code and want versioned updates and removal through `claude plugin` | Plugin |
| You also use Codex, Cursor, or Antigravity, or want one install across several agents | `npx skills` |
| You want only some skills (`--skill hyper-git`) or a different set per project | `npx skills` (the plugin installs all 41 skills) |
| You want to call skills without a prefix, as in `/hyper-git` | `npx skills` |

Remove the existing install before switching. To move from `npx skills` to the plugin, delete the hypercore skills with `remove` from [Installation and lifecycle](#installation-and-lifecycle), then run the plugin commands above. To move from the plugin to `npx skills`, run `claude plugin uninstall hypercore@alpoxdev`, then follow the steps below.

## Installation and Lifecycle

`npx skills` needs Node.js 22.20 or newer (`skills@1.12.2`, checked 2026-12-29).

Install every skill globally. `--skill '*'` selects all skills. With `-y` and no agent named, the target is chosen in this order: when run inside an agent, that agent plus the universal agents; when Eve is installed, Eve only; when no agent is detected, every agent the CLI knows; otherwise the detected agents plus the universal agents. Use `-a` to name specific agents.

```bash
npx skills add alpoxdev/hypercore --skill '*' -g -y
```

You can choose skills and agents separately. Both accept the wildcard (`'*'`) or a list of names:

```bash
npx skills add alpoxdev/hypercore --skill '*' -a claude-code codex -g -y   # all skills → named agents
npx skills add alpoxdev/hypercore --skill hyper-git hyper-documentation -g -y     # several skills
npx skills add alpoxdev/hypercore --all -g                                 # all skills → all agents
```

`--all` is short for `--skill '*' --agent '*' -y`. To install every skill, use `--skill '*'` instead: `--all` ignores agent detection and targets every agent the CLI knows (78 as of 2026-12-29), which creates home directories for agents you do not use and prints failures for agents without global installs (Eve, PromptScript).

Without `-g`/`--global`, skills are installed only in the current project. `--copy` makes independent copies; without it, the CLI picks a canonical copy or symlinks depending on the targets.

`remove` accepts `--all` too: `npx skills remove --all -g` deletes every global skill. It implies `-y`, so it deletes without a confirmation prompt (per the `vercel-labs/skills` source, 2026-11-04). It is rejected when combined with skill names, and `remove -a` does not accept `'*'`, so name the agents.

The same CLI manages the rest of the lifecycle:

```bash
npx skills list -g
npx skills update -g
npx skills remove hyper-git -g
npx skills use alpoxdev/hypercore --skill hyper-git
npx skills find hypercore --owner alpoxdev
npx skills init my-skill
```

`update` relies on a lock that records the remote source. Items installed from a local path stay in the lock as `sourceType: local` and are skipped, and manual copies have no lock entry, so reinstall them from the remote source as shown below to manage them with `update`. The Claude Code plugin is independent of this lock and is updated with `claude plugin update`. `remove` finds and deletes the install directory even without a lock (per the `vercel-labs/skills` source, 2026-11-04).

### Migrating manual copies or installs without a lock

1. Back up your existing skills, then remove manually copied skill directories and installs from other routes, including the Claude Code plugin.
2. Reinstall from the real remote source with the scope and agents you want.
3. Check with `npx skills list -g --json` and the project `skills-lock.json` or global `.skill-lock.json` that the source is `alpoxdev/hypercore`.
4. Use `update` and `remove` from then on.

```bash
npx skills add alpoxdev/hypercore -a codex --skill '*' -g -y
npx skills list -g --json
npx skills update -g
```

Codex is a universal agent, so its canonical install path is `<cwd>/.agents/skills` for a project and `$HOME/.agents/skills` globally. `$CODEX_HOME/skills` is not the primary destination for install or list. When Claude and Codex are installed together, Codex uses the canonical path and the CLI may create symlinks in the Claude path.

The `skills` lock records whether `--copy` was used, and `update` restores that choice (per the `vercel-labs/skills` source, 2026-11-04). The global lock also records the last agent selection, but only as the default for the next `add`, so an `update` that keeps the original agent mix is not guaranteed. If you need a specific topology, `add` the same remote source again with the options you want. After a partial `remove`, provenance is not guaranteed either: if you remove only some agents and want to keep updating the remaining files, reinstall from the remote source.

### Use directly from source

You can also clone the repository and use it as is. Skills have no build step; they are Markdown documents, bash scripts, static assets such as HTML, CSS, and JSON, and eval fixtures.

```bash
git clone https://github.com/alpoxdev/hypercore.git
# copy the skill directory you want into your project
cp -R hypercore/skills/hyper-git your-project/.claude/skills/
```

## Quick Examples

After installation, ask in natural language or start with a slash command.

```text
/hyper-git            # commit changes in logical groups and push (also worktree, issue, and workflow modes)
/hyper-documentation  # create or refactor a README, AGENTS.md, runbook, rule pack, or reusable prompt (never CLAUDE.md)
/hyper "<task>"         # pick the right chain of hyper skills (research, architecture, plan, execute, ...) and run it end to end
/hyper-research "<topic>"  # cited multi-source research report
/hyper-aso "<app>"      # App Store and Google Play listing audit, pre-launch setup plan, or score-improvement loop
/hyper-plan "<task>"    # write a decision-complete work plan and continue into hyper-execute by default
/hyper-debate "<task>"  # only on an explicit request: five perspectives, three rounds, one approval, then a plan
/hyper-execute <slug>  # run a .hyper/plans plan in per-wave worktrees with verification
/hyper-mass "<task>"    # run dependent subtasks as a phased, parallel DAG
/hyper-mcp "<task>"     # build, audit, fix, migrate, or connect an MCP server or client, or prepare registry metadata
/hyper-decision "<task>" # questions, callers, evals, audits, and routes for decision APIs that return typed judgments
/hyper-database "<task>" # schema design, online migrations, query and index tuning, engine choice, and DBA operations
/hyper-design "<task>"   # design, restyle, mock up, or audit an interface without generic AI patterns
/hyper-browsing "<target>"  # recover pages a plain request cannot open (403, WAF, challenge, JavaScript, removed) with provenance
/hyper-frontend "<task>" # build, fix, match, or browser-check web UI with rendered evidence labels
/hyper-uiux-design "<screen>" # settle app or web screens before code: mockup images plus matching standalone HTML
/hyper-prd "<idea>"     # one prd.md for web, iOS, Android, or desktop with testable requirements
/hyper-report "<subject>"  # render a report from one Markdown source to HTML, PDF, page images, or DOCX and measure the layout
/hyper-deploy "<task>"   # readiness check, first setup, deploy, config change, or failure repair on Railway, Cloudflare, Docker, Compose, or a VPS
/hyper-google-analytics "<task>"  # audit, install, configure, analyze, or diagnose GA4 with request and read-back evidence
/hyper-google-tagmanager "<task>"  # audit, install, configure, verify, or diagnose GTM behind a publish approval gate
/hyper-diagram "<subject>"  # structure, flow, sequence, ERD, state, class, tree, mind map, timeline, or Gantt as HTML and JPG (PDF on request)
/hyper-data "<question>"  # compute an answer from CSV, Parquet, JSON, or an export, with the query, row counts, and input digest
/hyper-excel "<task>"   # inspect or patch .xlsx, .xlsm, and CSV; untouched parts stay byte-identical
/hyper-docx "<task>"    # build, inspect, or revise .docx with tracked changes, comments, and verified layout
/hyper-hwp "<task>"     # read, fill, edit, or convert Hangul .hwp and .hwpx with round-trip checks
/hyper-pdf "<task>"     # extract, create, merge, split, watermark, encrypt, OCR, or check PDFs
/hyper-loop "<goals>"   # finish several dependent goals with fresh evidence per criterion and a final gate
/hyper-debug "<failure>"  # reproduce a failure, prove the cause with a toggle, and fix it when asked
/hyper-tdd "Add free shipping over 50,000 won, test first"  # see the uncovered boundary fail, then implement it
/hyper-review "<target>"  # pass, fail, or inconclusive verdict on a diff, branch, PR, or working tree; fixes only when asked
/hyper-cleanup "<task>"  # remove dead weight without changing behavior, with restored mutations proving each test deletion
```

Natural language works too. "Rewrite this project's README" or "Create an AGENTS.md for this repository" starts `hyper-documentation`; "commit and push what I just changed", "make a worktree for issue 42", or "merge into dev and main and push" starts `hyper-git`.

Call the requirements interview by name, for example `/hyper-interview "order history CSV export"`. Use `$hyper-interview` in Codex, `/hypercore:hyper-interview` in the Claude Code plugin, and `/skill:hyper-interview` in omp. To continue into implementation, include that scope in the call.

## Using hyper

`hyper` is the entry point: describe the job and it picks the stage skills it needs and runs them in order. It first prints a `[라우팅: <stage> -> ... | 전달: <mode> | 상태 파일: ...]` line (route, delivery, state file) and a `근거:` line (the evidence for each stage), then a `[현재 단계: k/N ...]` line at every stage. Progress is saved in `.hyper/workflows/<slug>/state.json` and `.hyper/workflows/<slug>.md`.

One chain uses at most four core stages. `hyper-plan` and `hyper-execute` count separately; `hyper-git` and the companion skill `hyper-browsing` do not count. When a job needs a fifth stage, `hyper` reports it as the next job. Work that one skill owns from start to finish, such as a PRD, screen mockups, a diagram, a test-first feature, or an office document, stays outside the chain and `hyper` points you to that skill ([independent skills](skills/hyper/references/routing-examples.md#3-independent-skills-outside-the-chain)).

### Common chains

| Example request | Chain |
|---|---|
| "Add payment retries" | `hyper-plan` -> `hyper-execute` |
| "Refactor the folder structure" | `hyper-architecture` -> `hyper-plan` -> `hyper-execute` |
| "Compare state management libraries and adopt one" | `hyper-research` -> `hyper-plan` -> `hyper-execute` |
| "Register these bugs as issues" | `hyper-issue` -> `hyper-plan` -> `hyper-execute` (from registration through the lane work) |
| "Only register this bug as an issue" | `hyper-issue` |
| "Run the label:bug issues as a batch" | `hyper-issue` -> `hyper-plan` -> `hyper-execute` |
| "Create a skill, then merge to dev and push" | `hyper-skill` -> `hyper-git` |
| "Fix the payment bug and deploy to staging" | `hyper-plan` -> `hyper-execute` -> `hyper-deploy` |
| "The deploy failed; read the logs and fix it" | `hyper-deploy` |
| "Write the questions and caller to move a label-only GPT call to a decision model" | `hyper-decision` |
| "Apply the client feedback, then merge to dev and main and push" | `hyper-feedback` -> `hyper-git` (with large items: `hyper-feedback` -> `hyper-plan` -> `hyper-execute`) |
| "The footer is pushed out when the table grows; scroll only the body" | `hyper-frontend` (`hyper-design` -> `hyper-frontend` when the look is also open) |
| "Add GA4 to the site" | `hyper-google-analytics` (`hyper-google-analytics` -> `hyper-git` to merge and push as well) |
| "Add GTM and a purchase event tag" | `hyper-google-tagmanager` (`hyper-google-analytics` -> `hyper-google-tagmanager` when GA4 property settings change too) |
| "Total revenue by region from this CSV" | `hyper-data` |
| "Keep going until all three goals are done" | `hyper-loop` (`hyper-loop` -> `hyper-git` to merge and push) |
| "This test fails sometimes; find out why and fix it" | `hyper-debug` (`hyper-debug` -> `hyper-plan` -> `hyper-execute` when the fix spans several files) |
| "Only review this branch; do not fix anything" | `hyper-review` (`review-and-fix` when you ask for repairs) |
| "Clean up dead code in src/pricing/ without changing behavior" | `hyper-cleanup` (`hyper-cleanup` -> `hyper-git` with delivery) |

### Delivery

| What you say | Result |
|---|---|
| (nothing) | Local changes only, no push |
| "open a PR" / `--make-pr` | One PR per wave, not merged |
| "ship it" / `--ship` | PR, CI check, then merge |
| "just the plan" / `--plan-only` | Writes the plan file and stops |
| "continue" | Reads an open handoff memo (`.hyper/handoff/`) that matches the current branch first, then resumes at the last stopped stage |

### Issue batches

To handle several tasks at once, record issues first and run them as a batch. Ask `hyper` to register issues, or name issue numbers as in `hyper-issue #1~3`, and one run covers registration (or reading the numbers), lane grouping, and the work in each lane. If you only want the record or the manifest, say "register only" or "manifest only".

```mermaid
flowchart LR
  A[hyper-issue<br/>issues + hyper block] --> B[hyper-issue batch<br/>fixed list, lane manifest]
  B --> C[hyper-plan<br/>lane = wave]
  C --> D[hyper-execute<br/>parallel lanes in .hyper/worktree]
  D --> E[verify once, then land on dev]
```

- Issue titles and bodies are written in English, like commit messages, so an agent in a fresh session can read them. Run reports and the batch manifest are in Korean.
- Overlap is judged from the `hyper:` block in each issue's `## Scope` (`touches`, `depends_on`, `conflicts_with`, `verify`), so the batch does not re-investigate the code.
- Issues that touch the same files run in order in one lane; only disjoint lanes run in parallel (four at most by default).
- Worktrees live in `.hyper/worktree/` inside the repository, and `.hyper/` is added to `.gitignore` first when it is missing.
- Landing uses `merge` by default; use `--land cherry-pick` for linear history.
- A batch pays off from about three tasks that touch different files. For one or two, a single `hyper-plan` is cheaper.

## Skill Catalog

Grouped by purpose. Some skills would fit more than one group.

### Skills and documents

| Skill | Description | Requires |
|------|------|------|
| `hyper-skill` | Creates a reusable agent skill or refactors an existing skill's instructions, examples, and validation. | All |
| `hyper-documentation` | Works in one of five modes: `readme` (grounded in the codebase), `agents-md` (`AGENTS.md`; no translation mirrors, no `CLAUDE.md`), `prompt` (reusable prompts, templates, packs, and eval fixtures), `docs` (AI-readable documents, runbooks, rule packs), and `memory` (agent memory files: index and topic files, size budget, what not to store, update and expiry rules). | All |
| `hyper-prd` | Writes, updates, or reviews a web, iOS, Android, or desktop PRD as one `prd.md`, with a question limit by size, testable EARS requirements, acceptance scenarios, and a handoff block. | All |
| `hyper-report` | Renders a finished report (briefing, research, proposal, status, analysis, one-page summary) from one Markdown source to HTML, print PDF, page PNG/JPG, DOCX, and Markdown. Fixes the audience and decision first, ties every number and claim to a source, and measures page breaks, overflow, and clipped figures. | bash 3.2+ & awk; Chromium-family headless browser (HTML, PDF, PNG), `sips` or ImageMagick (JPG), `textutil` (DOCX) |

### Requirements interview

| Skill | Description | Requires |
|------|------|------|
| `hyper-interview` | When called by name, reads the code and documents first, then asks one question at a time about what only a person can decide. Confirms a summary of scope, constraints, and acceptance, and continues into implementation only when asked. | Interactive agent |

### Architecture

| Skill | Description | Requires |
|------|------|------|
| `hyper-architecture` | Detects the stack (Next.js, TanStack Start, Vite + TanStack Router, Astro, Expo, Lynx, Hono, Axum, Tauri, Electron, Rust CLI, WASM, MCP server) and applies its built-in guide for structure, shared tooling (oxlint and Prettier, rustfmt and clippy), and measured performance rules. | All; bundled checks need bash 3.2+ & jq 1.6+ |

### Build, deploy, and release

| Skill | Description | Requires |
|------|------|------|
| `hyper-deploy` | Detects the target from repository files (Railway, Cloudflare Workers, Docker image, docker-compose, or a VPS with Kamal, Coolify, or Dokploy) and handles readiness checks, first setup, deploys, configuration changes, and log-based repair. Success is judged only by the platform's final state and health check. Production rollback, data, deletion, cost, DNS, and firewall changes need explicit approval. Saves a report in `.hyper/deploy/`. | Checks: Node.js, Rust, or Python toolchain, bash 3.2+ & jq 1.6+. Deploys: the target CLI (railway, wrangler or cf, docker with compose/buildx, kamal, ssh) and credentials in the environment |

### Git workflow

| Skill | Description | Requires |
|------|------|------|
| `hyper-git` | Four modes: `commit` (logical commits, automatic push, `&& <branch>` propagation), `worktree` (create, enter, clean, and recover `.hyper/worktree/<name>`), `issue` (read, create, comment on, and close `gh` issues, and branch from them), and `workflow` (branch strategy, PRs, merge into named branches and push). Publishes or merges into protected branches only on request. | bash 3.2+ & git; authenticated `gh` for issue and workflow modes |

### Planning and orchestration

| Skill | Description | Requires |
|------|------|------|
| `hyper` | The entry point for a whole development job. Picks the shortest chain of stage skills that the request justifies, saves its state on disk, checks each stage's artifact before the next one, and reports the result. See [Using hyper](#using-hyper). | Skill loading or files side by side; each stage's own requirements |
| `hyper-plan` | Explores first, writes a decision-complete work plan in `.hyper/plans/`, and continues into execution unless you say otherwise. | All |
| `hyper-debate` | Only on an explicit request for adversarial planning. Five fixed perspectives (skeptic, validator, researcher, architect, creative) challenge the premises over three rounds, keep receipts in `.hyper/debate/<slug>/`, and after one approval turn the surviving findings into `.hyper/plans/<slug>.md`. Without subagents it runs sequentially and says so. | All; parallel subagents optional |
| `hyper-execute` | Runs a plan's checkboxes to the end: delegates, verifies, and merges wave by wave in worktrees, with optional PR delivery. | git worktree; subagents optional |
| `hyper-issue` | Registers confirmed findings or decided work as English issues for a fresh agent session, and groups open issues or numbers such as `#1~3` into disjoint lanes in a batch manifest. Hands the lanes to `hyper` when you want the work done; it never implements anything itself. | Authenticated tracker CLI (`gh`); drafts to disk without write access; `hyper` to run lanes |
| `hyper-mass` | Defines dependent subtasks as a graph and runs them phase by phase in parallel, with retry, repair, and resume. | All |
| `hyper-loop` | Finishes several dependent goals through the goals, ledger, and final gate in `.hyper/loop/`. Binds evidence to a worktree fingerprint so code changes mark it stale, stops after the same failure three times, and completes only when every criterion has fresh evidence. Never pushes, merges, or opens a PR. | bash 3.2+ & jq 1.6+ & git |
| `hyper-handoff` | Replaces a long conversation with one memo, `.hyper/handoff/<slug>/memo.md`, when context runs out or the session, agent, or machine changes. A reader without the conversation must answer six fixed questions from the memo alone (at most two repairs). The next session restates it in three lines, checks it against the repository, and continues. The memo is evidence, not permission: push, deploy, or delete still need your current request. It is gitignored and never holds secrets. | File access and a shell; a subagent reader is optional (otherwise recorded as a self-check) |

### Research, debugging, and QA

| Skill | Description | Requires |
|------|------|------|
| `hyper-data` | Computes the answer to a question about CSV, Parquet, JSON, spreadsheet, or database-export data. Detects installed engines (DuckDB, Polars, pyarrow, matplotlib), reports a missing one instead of installing it, and picks a full read or streaming by free memory. Draws charts only on request. Saves the answer, query, row counts, timing, and input digest in `.hyper/data/`. | bash 3.2+ & jq; Python with duckdb or polars, or the `duckdb` CLI |
| `hyper-research` | Splits a question into axes, converges over expanding waves, and gates high-risk claims in a cited multi-source Markdown report. Opens blocked sources through a page-access skill such as `hyper-browsing` and records their provenance. | All |
| `hyper-browsing` | Recovers pages a plain request cannot open, in tiers: 0 official endpoints, 1 headless request grid, 2 archive copies, 3 own browser, 4 connected browser. Does not treat HTTP 200 as success, labels provenance (`live`, `api`, `reader`, `snapshot`, `rendered`), and logs attempts in `.hyper/browsing/`. Reports the boundary at login walls, paywalls, CAPTCHA solving, cookie copying, and proxies even when asked. | Shell with curl; jq, curl_cffi, yt-dlp, and browser automation optional (missing tiers are `skipped`) |
| `hyper-feedback` | Splits a change request from a user, client, or planner (feedback, complaint, ticket, meeting notes, wording) into atomic items, finds every place to change with a nine-point impact checklist, then applies and verifies it. Asks only when readings diverge widely or a change is irreversible. Items beyond its direct-edit budget become a brief in `.hyper/feedback/`. | All |
| `hyper-debug` | Starts from the smallest reproduction of a stack trace, failing or flaky test, crash, or wrong output, narrows at least two hypotheses on different axes, and proves the cause with a toggle. Fixes minimally, red to green, when asked, and removes its instrumentation. Retry wrappers, longer sleeps, quarantine, and test deletion are not accepted as fixes. Logs in `.hyper/debug/`. | All |
| `hyper-tdd` | Before writing a test, checks where the expected value comes from and which defect existing checks would miss. Features go red, green, refactor; test-only requests leave the implementation alone. | The project's test runner |
| `hyper-review` | Judges an existing diff, commit range, branch, PR, or working tree. The leader fills a QA matrix on the real surface, and one independent read-only reviewer applies an eight-item rubric, a test-quality gate, and smell triggers. The verdict is bound to a content identity, so later changes mark it stale. Edits files only when you ask for confirmed blockers to be fixed. Saves a report in `.hyper/review/`. | All |
| `hyper-cleanup` | Behavior-preserving cleanup of working code. Names candidates in nine classes with KEEP exceptions, places them on a delete, reuse, platform, or simplify ladder, and locks behavior with a baseline command before the first edit. Each deleted or merged test is judged with a source mutation that is restored byte for byte. Ends its `.hyper/cleanup/` report with a `Result:` line. | bash 3.2+ & jq; `shasum` for mutation proof |
| `hyper-design` | Designs a new screen, restyles an existing UI, builds a staged product shot for a hero or demo, or audits and removes generic AI patterns. Goes from a brief through numeric floors (WCAG 2.2, platform, KRDS), a static detector, and an independent review to an evidence-based delivery gate. Saves in `.hyper/design/`. | bash 3.2+ & jq 1.6+; browser optional |
| `hyper-pptx` | Builds a .pptx from one JSON spec and checks every slide image before delivery. Tables, charts, images, and speaker notes are real OOXML parts, and overflow is caught at render time. For someone else's deck, it reads first and changes only the named text, fonts, or slides. | bash 3.2+ & jq & zip; Chromium-family browser for previews, PNG, PDF, and layout checks |
| `hyper-frontend` | Builds, fixes, or matches web UI and checks it in a real browser: scroll ownership, state matrix, motion purpose and reduced motion, then a capture matrix with `static`, `rendered`, or `not verified` labels. Saves in `.hyper/frontend/`. Visual direction and audits belong to `hyper-design`. | Browser optional |
| `hyper-uiux-design` | Settles app and web screens (mobile, tablet, web; light and dark) before implementation. Summarizes patterns from public UI references without login or bulk collection, fixes tokens, writes complete screen content, renders mockups through `hyper-imagegen`, reviews them within a limit of three briefs per screen, then builds matching standalone HTML and a handoff note in `.hyper/uiux-design/`. Wireframes with bars in place of text fail review. Visual direction belongs to `hyper-design`, product code to `hyper-frontend`. | The runtime's image tool and `hyper-imagegen`; web reading and browser comparison optional (skips are reported) |

### Content and search

| Skill | Description | Requires |
|------|------|------|
| `hyper-seo` | SEO, AEO, GEO, and LLMO audit and improvement report, score-improvement loop, and search setup plan for a site launch (crawler policy, registration, measurement). | All |
| `hyper-aso` | App Store and Google Play listing audit, pre-launch listing setup, and score-improvement loop. Grades metadata, keywords (with Korean byte counts), screenshots, localization, ratings, custom pages and experiments, quality signals, policy risk, and web-to-app links against official limits. | jq 1.6+ (checks results.json) |
| `hyper-google-analytics` | Audits, installs, configures, analyzes, and diagnoses GA4, verified through code, real `/g/collect` requests, and property read-back. Permanent filter and retention changes wait for approval. Saves in `.hyper/google-analytics/`. | bash 3.2+ & curl; `analytics.readonly` or `analytics.edit` credentials for the Data and Admin APIs |
| `hyper-google-tagmanager` | Installs GTM with the current official snippet in the right place for each framework (Next.js, Nuxt, Astro, SvelteKit, Vite, WordPress), including SPA page views, CSP nonces, and consent defaults. Audits the repository, served pages, and container exports with three bundled scripts; sets up the dataLayer, tags, triggers, e-commerce, and Consent Mode v2; verifies firing; and diagnoses duplicates, consent order, and empty containers. Publishing, deletion, permissions, and live consent changes need explicit approval. Saves in `.hyper/gtm/`. | bash 3.2+ & jq 1.6+ & curl; browser automation for rendered checks; your credentials for the container API |
| `hyper-imagegen` | Generates or edits an image with the image capability it observes, or saves a ready-to-use prompt where none exists. | Capability-based |
| `hyper-diagram` | Turns any structure into the matching type (architecture, flowchart, dataflow, sequence, state, erd, class, tree, mindmap, timeline, gantt, layers) from a JSON spec, with ELK layout, colors by kind, an automatic legend, and a light/dark toggle. Delivers standalone HTML and a 2x JPG, plus a one-page vector PDF on request, after checking overlaps, overflow, and lines crossing boxes. | bash 3.2+ & jq; Chromium-family browser; graph types download elkjs 0.12.1 once and check its SHA-256 |

### Domain tools

| Skill | Description | Requires |
|------|------|------|
| `hyper-database` | Detects the engine (PostgreSQL, MySQL/MariaDB, SQLite, Redis, Valkey, MongoDB, DynamoDB, Cassandra/ScyllaDB, distributed and serverless SQL) and uses its built-in guide for schema design, online migrations, query and index tuning, engine choice, and operations (backup and restore, replication and failover, pooling, security, upgrades, monitoring). Saves in `.hyper/database/`. | bash 3.2+ & jq 1.6+ for detection; engine client and a disposable database for live checks |
| `hyper-mcp` | Builds MCP (Model Context Protocol) servers and clients, audits and fixes security and conformance, migrates to the 2026-07-28 revision, connects host configuration, and prepares registry metadata. Verifies with MCP Inspector and saves in `.hyper/mcp/`. | Target language toolchain; MCP Inspector needs Node.js 22.23.4+, 24.22.1+, or 26.12.1+ |
| `hyper-excel` | Reads, analyzes, creates, and edits .xlsx, .xlsm, and CSV by working on the OOXML package directly. Patches only the named cells, proves untouched parts with SHA-256, and compares recalculated formulas with cached values to catch short sum ranges, stale caches, 100x percent errors, and swapped dates. Handles cp949 CSV and Korean won and date formats. | Python 3.8+ standard library; openpyxl optional for an independent read |
| `hyper-docx` | Creates, reads, edits, and reviews .docx. Builds from a declarative JSON spec, changes only the named parts of an existing package, keeps tracked changes and comment anchors, and produces accepted or rejected copies. `verify` checks the package, and rendered pages prove the layout. Supports Korean official-document conventions. | Python 3.8+ standard library; Chromium-family headless browser or LibreOffice for layout proof |
| `hyper-hwp` | Reads, edits, and creates Hangul documents (.hwp 3.x and 5.x, .hwpx) with the rhwp CLI. Extracts text, outlines, tables, and form fields as JSON, changes only the named text, cells, or fields, builds new documents from a JSON spec, and converts between HWPX and HWP5. Proves edits with round-trip checks and conversions with `convert --verify`. | rhwp CLI v0.9.0+ (Rust binary; no Python, Node, or Hangul needed), bash 3.2+; PDF, SVG, and PNG need a Skia build and a Korean webfont cache |
| `hyper-pdf` | Reads, creates, edits, and verifies PDFs. Extracts text, tables, images, form fields, and metadata; produces Korean contracts, invoices, and reports from HTML or a JSON layout spec; and merges, splits, rotates, watermarks, stamps, encrypts, decrypts, fills, flattens, and OCRs. `check` reports font embedding, language tags, the structure tree, and scanned pages. | macOS 11+ (PDFKit, CoreGraphics, CoreText, Vision), bash 3.2+; one Chromium-family browser for the HTML path only |
| `hyper-decision` | For decision APIs that return a typed judgment (yes/no probability, choice, score, image box) instead of prose: TypeSafe Jev, OpenAI Decisions, Perplexity, Liquid, Cloudflare Clef, Vercel AI SDK and AI Gateway, OpenRouter, or emulation on a general LLM. Covers the fit check, questions per dialect, callers, templates, eval plans, audits of label-only LLM calls, and routes, with an offline request checker. | bash 3.2+ and jq (optional); network and an API key only for approved live calls |

41 skills in total. Content, marketing, and business skills live in a separate repository, [Hypercore Business](https://github.com/alpoxdev/hypercore-business) (access required). To add a skill, add a `skills/<name>/` directory; see [Creating skills](#creating-skills) for its shape.

## Example Scenarios

**1) The README of an existing project is out of date**

```text
Read this repository carefully and rewrite the README
```

The `readme` mode of `hyper-documentation` scans the manifests, entry points, scripts, license, and existing documents, then picks sections that fit the kind of project (CLI, library, plugin, and so on). It does not invent commands or APIs, and marks what it cannot confirm with `<!-- TODO -->`.

**2) Ship collected changes safely**

```text
/hyper-git ALL
```

Splits the changes into logical Conventional Commits and pushes only after every commit succeeds. Force pushes to `main` or `master` are blocked.

**3) Check before deploying**

```text
/hyper-deploy "only run the pre-deploy check"
```

Reproduces project gates such as lint, typecheck, and build, and traces, fixes, and rechecks any failure. The same skill can go on to deploy, change configuration, or diagnose a failure. A passing check is not approval to deploy.

**4) Create a new skill**

```text
/hyper-skill "turn the workflow I use most into a skill"
```

`hyper-skill` produces a skill folder with trigger design, resource placement, and a validation checklist.

## Project Structure

```text
hypercore/
├── .claude-plugin/        # Claude Code plugin (plugin.json) and marketplace (marketplace.json) manifests for skills/
├── .codex-plugin/         # Codex plugin manifest (for awesome-codex-plugins; points at skills/)
├── .cursor-plugin/        # Cursor plugin manifest (plugin.json; reads skills/ from its default location)
├── assets/                # repository-level static assets such as the plugin icon and README image
├── instructions/          # working guidance for LLMs (context, harness, loop, graph, mcp, sourcing, validation, ...)
├── scripts/               # source, lifecycle, and plugin manifest checks and helpers
├── README.md              # this document (English, default)
├── README.ko.md           # Korean translation
└── skills/                # single source of the 41 skills (canonical SKILL.md in each folder)
```

The standard shape of one skill:

```text
skills/<name>/
├── SKILL.md               # canonical English file: trigger, workflow, validation
├── rules/                 # reusable policies and checklists (optional)
├── references/            # external documents, schemas, and detail (optional)
├── scripts/               # deterministic helpers (optional)
└── assets/                # output templates and resources (optional)
```

## Creating Skills

To make your own skill:

1. Run `/hyper-skill "<description>"` to go from an empty folder to a lean `SKILL.md`.
2. Write only the canonical English `SKILL.md` and the supporting Markdown it needs. Do not create translation mirrors.
3. After the PR lands, run `npx skills add alpoxdev/hypercore --list` to confirm that the remote `skills/` source exposes it.

For design guidance, see [`skills/hyper-skill/SKILL.md`](skills/hyper-skill/SKILL.md) and [`instructions/`](instructions/).

## Instruction Base

The `instructions/` folder holds the working principles that every skill follows.

Unlike `skills/`, `instructions/` is maintained as **bilingual pairs**: `X.md` is English and `X.ko.md` is Korean. Change both together, because they must carry the same contract.

| Area | Location | Purpose |
|---|---|---|
| Context Engineering | [`instructions/context-engineering/`](instructions/context-engineering/) | Runtime-neutral design of prompts, context, and tool instructions |
| Harness Engineering | [`instructions/harness-engineering/`](instructions/harness-engineering/) | Prompts, agents, and tool use managed as a testable harness |
| Loop Engineering | [`instructions/loop-engineering/`](instructions/loop-engineering/) | Autonomous agent loops (goal, time, or event driven) with stop conditions |
| Graph Engineering | [`instructions/graph-engineering/`](instructions/graph-engineering/) | Multi-step and multi-agent work as nodes, edges, and state |
| Skill Authoring | [`instructions/skill/`](instructions/skill/) | Structure, triggers, and validation of a reusable skill folder |
| AGENTS.md / CLAUDE.md | [`instructions/agents-md/`](instructions/agents-md/) | Writing agent instruction files for a repository |
| Cache | [`instructions/cache/`](instructions/cache/) | Keeping the reusable prefix of a prompt or skill stable |
| Autoresearch | [`instructions/autoresearch/`](instructions/autoresearch/) | Autonomous iteration harness with a goal, metric, and rollback |
| MCP | [`instructions/mcp/`](instructions/mcp/) | Building, connecting, securing, and verifying servers and clients for MCP 2026-07-28 |
| Sourcing | [`instructions/sourcing/`](instructions/sourcing/) | Research, search, and source verification |
| Validation | [`instructions/validation/`](instructions/validation/) | Checks to pass before claiming that work is done |

For how to apply them, see [`instructions/README.md`](instructions/README.md) (Korean: [`instructions/README.ko.md`](instructions/README.ko.md)).

## Development

Only the checks under `scripts/` (`bash scripts/verify.sh`) need to run. Skills have no build step, because their Markdown, bash scripts, static assets, and eval fixtures are used as is.

```bash
bash scripts/verify.sh                                                      # verify the whole repository
bash scripts/validate-skills-corpus.sh --root skills --only <skill> --json   # check the structure of one skill
```

GitHub Actions runs the checks below. The checks live in `scripts/`; the workflows only call them.

| Workflow (job) | When | What |
|---|---|---|
| `verify.yml` (`verify`) | PRs and pushes to `dev` and `main`, manual runs | All of `bash scripts/verify.sh` (shellcheck, tests, corpus, parity, standards, lifecycle, plugin manifests, frontmatter, harness) |
| `verify.yml` (`sources`) | Same | `bash scripts/check-sources.sh --offline` (date format, 300-line limit) |
| `verify.yml` (`plugin-manifests`) | Same | `bash scripts/check-plugin-manifests.sh` and `claude plugin validate .` (no login needed) |
| `codex-plugin-scanner.yml` (`scan`) | PRs and pushes to `dev` and `main` | Codex plugin quality check |
| `links.yml` (`links`) | Every Monday, manual runs | `bash scripts/check-sources.sh --strict` (with external links). Link status changes independently of PRs, so it does not block merges |

`.github/dependabot.yml` opens weekly PRs against `dev` that update the pinned GitHub Actions versions.

When you add a skill:

1. Update the skill tables in both READMEs ([English](#skill-catalog), [Korean](README.ko.md#스킬-카탈로그)) and check the output of `npx skills add alpoxdev/hypercore --list`.
2. Validate the structure with `bash scripts/validate-skills-corpus.sh --root skills --only <skill> --json` and `bash scripts/verify.sh`.

### Versions and releases

The whole repository shares one SemVer version. The source is `version` in `.claude-plugin/plugin.json`, and the `.codex-plugin` and `.cursor-plugin` manifests follow it. Bump the version only on `dev`.

1. On `dev`, run `bash scripts/bump-version.sh minor` (or `major`, `patch`, `X.Y.Z`). It sets the same value in all three manifests and checks them with `check-plugin-manifests.sh`. A version that is not higher, or an invalid argument, exits 1 without changing any file. It does not commit, tag, or push.
2. Commit the changed manifests and merge the `dev` → `main` PR.
3. On the push to `main`, `.github/workflows/release.yml` creates the tag `v<version>` and a GitHub Release with generated notes. If both already exist, it creates nothing and succeeds.

`release.yml` runs only when the repository variable `RELEASE_ENABLED` is `true`. Until then, merging to `main` creates no tag or release. Turn it on with `gh variable set RELEASE_ENABLED --body true`, then run Release manually in Actions (`workflow_dispatch`) to create the first release for the current version.

## Contributing

PRs are welcome:

1. Open an issue, or describe your intent in an existing one (Korean or English).
2. Make the change on a new branch and create Conventional Commits with `hyper-git`.
3. For skill changes, update only the canonical English `SKILL.md` and its supporting Markdown. For README changes, update `README.md` and `README.ko.md` together.
4. If you can, include the `bash scripts/verify.sh` result in the PR description.
5. Large structural changes follow the working principles in [AGENTS.md](AGENTS.md): small changes, requested scope only, and no reliance on global environment state.

## License

[MIT](LICENSE) © alpoxdev.

## Acknowledgements

- [Vercel Skills](https://github.com/vercel-labs/skills), the basis of the package structure and the `npx skills add` workflow.
- The agent skill ecosystem of the Claude Code, Codex, Cursor, and Antigravity teams.
- Every contributor. See [GitHub Contributors](https://github.com/alpoxdev/hypercore/graphs/contributors) for the full list.
