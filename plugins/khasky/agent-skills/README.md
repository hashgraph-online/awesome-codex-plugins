![Agent Skills](.github/banner.jpg)

# Agent Skills

[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE) [![Emojery](https://api.emojery.app/badge/github/khasky/agent-skills.svg)](https://emojery.app/react?t=github/khasky/agent-skills)

> [!NOTE]
> Agent Skills continues **[khasky/awesome-agent-skills](https://github.com/khasky/awesome-agent-skills)**, now archived. Coming from the `awesome-agent-skills` plugin: uninstall it and install `agent-skills` as shown in [Install as a plugin](#install-as-a-plugin).

Skills for AI coding agents: code review, test writing, design docs, debugging, security audits, refactoring, and cleaning up AI-written code and text. Each skill is a folder with a `SKILL.md` in the [Agent Skills](https://agentskills.io) format, distilled from public collections and large open-source practice, then sharpened on real repositories.

Works with Claude Code, Claude.ai, OpenAI Codex, Gemini CLI, Cursor, GitHub Copilot, opencode, Amp, Windsurf, Antigravity, Kilo Code, Qwen Code, Kimi Code, Grok Build, Droid, and any other agent that supports the standard.

## Repository layout

```text
skills/       # one folder per skill: SKILL.md, references/, evals/
scripts/      # lint.py, every gate CI runs, with its tests and the optional pre-commit hook
docs/         # skill dependencies, sources
assets/       # the plugin icon
AGENTS.md     # the rules for changing this repository
llms.txt      # index of every skill for LLMs
```

Plugin manifests live in `.claude-plugin/`, `.codex-plugin/`, `.grok-plugin/`, `plugin.json` (Agent Plugins 1.0, which Copilot CLI, Cursor and Antigravity read), `gemini-extension.json`, `qwen-extension.json` and `kimi.plugin.json`. Every version is tagged `vX.Y.Z` and published as a [release](https://github.com/khasky/agent-skills/releases); Kimi Code installs the latest one.

## Install as a plugin

The plugin installs every skill at once and updates with the repository. Pick the plugin or the [manual install](#install-manually), not both. The `khasky` marketplace also lists [Silverback](https://github.com/khasky/silverback) (`silverback@khasky`), so one `marketplace add` serves both plugins.

| Agent | Install | Update | Uninstall |
|---|---|---|---|
| Claude Code | `/plugin marketplace add khasky/agent-skills`, then `/plugin install agent-skills@khasky` | `/plugin marketplace update khasky`, or auto-update under `/plugin` → Marketplaces | `/plugin uninstall agent-skills@khasky` |
| Codex | `codex plugin marketplace add khasky/agent-skills`, then `codex plugin add agent-skills@khasky` | `codex plugin marketplace upgrade khasky`, then the `add` again | `codex plugin remove agent-skills@khasky` |
| GitHub Copilot CLI | `copilot plugin marketplace add khasky/agent-skills`, then `copilot plugin install agent-skills@khasky` | `copilot plugin update agent-skills` | `copilot plugin uninstall agent-skills` |
| Gemini CLI | `gemini extensions install https://github.com/khasky/agent-skills` (add `--auto-update` to follow the repository) | `gemini extensions update agent-skills` | `gemini extensions uninstall agent-skills` |
| Qwen Code | `qwen extensions install https://github.com/khasky/agent-skills` | `qwen extensions update agent-skills` | `qwen extensions uninstall agent-skills` |
| Kimi Code | `/plugins install https://github.com/khasky/agent-skills`, then `/reload` | the `/plugins` panel, Installed tab, then `/reload` | `/plugins remove agent-skills` |
| Droid (Factory) | `droid plugin marketplace add khasky/agent-skills`, then `droid plugin install agent-skills@agent-skills --scope user` | `droid plugin marketplace update agent-skills`, then `droid plugin update agent-skills@agent-skills --scope user` | `droid plugin uninstall agent-skills@agent-skills --scope user` |
| Grok Build | `grok plugin install khasky/agent-skills --trust` | `grok plugin update agent-skills` | `grok plugin uninstall agent-skills` |
| Cursor | `git clone https://github.com/khasky/agent-skills ~/.cursor/plugins/local/agent-skills`, then **Developer: Reload Window** | `git pull` in that folder | delete the folder |
| Antigravity CLI | clone the repository, then `agy plugin install <clone>` | `git pull` in the clone, then the `install` again | `agy plugin uninstall agent-skills` |
| Kilo Code CLI | clone the repository, then add its `skills` folder to `~/.config/kilo/kilo.jsonc`: `"skills": { "paths": ["C:/repos/agent-skills/skills"] }` | `git pull` in the clone | remove the path |

Qwen Code prefixes a plugin skill with the extension name: `agent-skills:code-review`. Kimi Code runs one as `/skill:agent-skills:code-review`. Droid reads the Claude Code marketplace and names it after the repository rather than the manifest's `name`, hence `agent-skills@agent-skills`. CI installs the plugin into Claude Code, Codex, Copilot CLI, Gemini CLI and Qwen Code on every push; the other rows follow each agent's documentation.


## Install manually

Without a plugin, the [skills CLI](https://github.com/vercel-labs/skills) copies or links the skill folders into each agent's own skills directory:

```bash
git clone https://github.com/khasky/agent-skills.git
cd agent-skills
npx skills add ./skills -g -s "*" -a claude-code codex gemini-cli -y
```

This installs every skill globally into Claude Code, Codex, and Gemini CLI. Change `-a` to pick agents (`-a "*"` installs to every detected agent). To skip the clone, `npx skills add khasky/agent-skills` installs straight from GitHub.

Update with `git pull` in the clone, or `npx skills update -g` if the CLI copied instead of linking (check `ls -l ~/.agents/skills`: an entry with no link target is a copy). Re-run `skills add` to pick up new skills.

Installing one skill alone (`-s <name>`) can leave a link into a sibling's `references/` dangling: [docs/skill-dependencies.md](docs/skill-dependencies.md) lists which skills to add with it.

### A skill that shares a name with a built-in command

One skill, `code-review`, has the name of a command Claude Code ships. Installed as a plugin nothing collides: the skill is `/agent-skills:code-review` and the built-in `/code-review` stays as it was. A manual install puts the folder at `~/.claude/skills/code-review`, and Claude Code then runs this skill for `/code-review` in place of its own.

The simplest way round it is the plugin. To keep a standalone install and both commands, leave that one skill out and add it under another name:

```bash
npx skills add ./skills -g -s "*" --exclude code-review -a claude-code -y
npx skills add ./skills -g -s code-review --rename change-review -a claude-code -y
```

The same two commands settle any other agent whose own command has a skill's name.

## Skills

### Code review

| Skill | What it does |
| --- | --- |
| [code-review](skills/code-review) | Reviews diffs and PRs for correctness, security, and team standards |
| [code-review-respond](skills/code-review-respond) | Responds to review feedback: verify before implementing, clarify, push back with reasoning |
| [code-jury-review](skills/code-jury-review) | Second opinion: blind reviewers on different models, a judge that cross-examines them and returns one verdict |

### Code quality and refactoring

| Skill | What it does |
| --- | --- |
| [code-standards](skills/code-standards) | Naming, structure, and patterns for consistent code across a team |
| [code-cleanup](skills/code-cleanup) | Behavior-preserving cleanup of AI-like code noise: comments, dead code, vague names, over-abstraction |
| [dependency-upgrade](skills/dependency-upgrade) | Executes dependency upgrades in risk-classified batches, with changelog-driven majors and verification between steps |
| [code-migrate](skills/code-migrate) | Ports code to another language, framework or runtime slice by slice, each slice compared with the old code on the same inputs |

### Testing

| Skill | What it does |
| --- | --- |
| [test-write](skills/test-write) | Designs and writes tests that catch real regressions, every test proven able to fail |
| [regression-sweep](skills/regression-sweep) | Read-only verification sweep against a recorded baseline: typecheck, lint, tests, wire contracts, deploy drift |
| [test-gap-audit](skills/test-gap-audit) | Read-only audit of missing, weak, stale or mis-scoped tests, ranked P0–P3, with a worklist for test-write |

### Design and planning

| Skill | What it does |
| --- | --- |
| [design-doc-write](skills/design-doc-write) | Design docs and ADRs: requirements first, real alternatives, a grounded recommendation, non-goals and rollout |
| [api-design](skills/api-design) | Designs or reviews HTTP API shape before code: resources, versioning, pagination, idempotency |
| [plan-simplify](skills/plan-simplify) | Simplifies a written plan against the code it changes: over-engineering, redundant guards, contradictions, as ranked cuts |

### Understanding code and concepts

| Skill | What it does |
| --- | --- |
| [code-explain](skills/code-explain) | Explains how a codebase works as one illustrated page: purpose, stack, structure, main flow, where to start reading, every claim cited |
| [code-docs-write](skills/code-docs-write) | Generates a full technical documentation set along the dependency graph: architecture, per-module and API reference, flows, operations, how-to guides |
| [concept-explain](skills/concept-explain) | Explains how a machine, algorithm, protocol or natural process works as one interactive offline page: a figure driven by a tested model, controls, guided steps, cited sources |

### Debugging and reliability

| Skill | What it does |
| --- | --- |
| [bug-fix](skills/bug-fix) | Reproduce → isolate root cause → fix → verify; no random edits |
| [performance-optimize](skills/performance-optimize) | Makes code measurably faster: Amdahl-ranked targets, fast proxy benchmarks checked by rank correlation, every gain confirmed on the full benchmark |
| [root-cause-analyze](skills/root-cause-analyze) | Root-cause analysis for incidents and process problems with no failing test: 5 Whys, fishbone, PDCA, A3 |
| [error-standards](skills/error-standards) | Consistent error handling, retries, and user-facing messages |
| [logging-standards](skills/logging-standards) | Structured logging, levels, and PII handling |

### Audits

All audits are read-only and end in a SHIP / FIX / BLOCK verdict where they gate a release.

| Skill | What it does |
| --- | --- |
| [architecture-audit](skills/architecture-audit) | Whole-project design: module boundaries, dependency direction, docs-vs-code drift, extensibility |
| [security-audit](skills/security-audit) | Injection, secrets, auth, dependency CVEs, CI/CD exposure, crypto misuse, with CWE-mapped fixes |
| [pentest](skills/pentest) | Authorization-gated penetration test per PTES and OWASP: scoping, recon, exploitation-to-proof, CWE/CVSS findings, retest |
| [leak-audit](skills/leak-audit) | What a public client (extension, app, SPA, CLI) reveals about the private backend; client hardening |
| [accessibility-audit](skills/accessibility-audit) | WCAG checks, each finding carrying its fix |
| [seo-audit](skills/seo-audit) | Crawling, indexing, on-page, structured data, rendering, hreflang, links, visibility to LLMs and agents |
| [performance-audit](skills/performance-audit) | Event loop, backpressure, memory and CPU, timeouts, retries, queues, Core Web Vitals, bundles |
| [database-audit](skills/database-audit) | Schema anti-patterns, query and index fit, integrity, concurrency, migrations, tenancy |
| [privacy-audit](skills/privacy-audit) | What personal data the code holds, where it flows, retention and deletion, consent, exposure |
| [dependency-audit](skills/dependency-audit) | Supply chain: lockfiles, typosquats, install scripts, CVE reachability, licenses |
| [landing-audit](skills/landing-audit) | Landing page conversion structure: primary CTA, form friction, message match, trust elements |
| [claims-audit](skills/claims-audit) | Public claims (site, README, store listing, privacy policy) against the code that decides them, then fixes drift |
| [image-ip-search](skills/image-ip-search) | Finds similar logos, brands, games and artwork from an image, checks trademarks, designs and licenses, and reports potential conflicts in chat |
| [slop-audit](skills/slop-audit) | AI-slop markers across code, tests, docs and CI, ranked and handed to code-cleanup |
| [social-warmup](skills/social-warmup) | Reads social feeds and discussions in Edge with a session timer, per-platform limits and exclusions |

### Git and repository operations

| Skill | What it does |
| --- | --- |
| [git-commit-plan](skills/git-commit-plan) | Plans a codebase as a bisectable commit series, each commit verified to build and test alone in a scratch clone |
| [git-history-reset](skills/git-history-reset) | Wipes a repo's history to a single Initial commit and force-pushes, behind a verified backup, secret scan and confirmation gate |
| [git-author-rewrite](skills/git-author-rewrite) | Rewrites a wrong author/committer identity across commits and force-pushes, behind the same gates |
| [git-history-rebuild](skills/git-history-rebuild) | Replays the same tree as a curated commit series from an approved plan, with a tree-hash proof that nothing was lost |
| [git-history-salvage](skills/git-history-salvage) | Read-only recovery of every commit a repo ever held, force-pushed history included |

### Agent maintenance

| Skill | What it does |
| --- | --- |
| [agents-md-write](skills/agents-md-write) | Writes an agent-agnostic `AGENTS.md` from the codebase's real commands, conventions and boundaries, with counted evidence |
| [skills-purge](skills/skills-purge) | Removes installed skills from every agent on the machine behind a keep list, an archive and a confirmation gate |

### Writing and text

| Skill | What it does |
| --- | --- |
| [copy-write](skills/copy-write) | Short product copy: headlines, descriptions, buttons, empty states, error messages, subject lines, CTAs |
| [humanize-en](skills/humanize-en) | Removes signs of AI generation from English text: cliches, filler, sycophancy, fake sources, chatbot markers |
| [document-edit](skills/document-edit) | Line-edits Markdown into clear, specific, publication-ready prose |
| [grammar-check](skills/grammar-check) | Advisory copy-edit: grammar, logic, and flow issues as suggestions, without rewriting |
| [translate-ru-en](skills/translate-ru-en) | Russian → English translation that preserves structure, formatting, and the author's voice |
| [style-mimic](skills/style-mimic) | Learns a website's writing style into a reusable style guide, then rewrites documents in that voice |

### Content marketing

| Skill | What it does |
| --- | --- |
| [content-voice-learn](skills/content-voice-learn) | Builds a reusable profile of the user's own writing voice from their posts, files, samples or an interview |
| [content-campaign-plan](skills/content-campaign-plan) | Plans a scheduled batch of platform-fit posts about a product, every claim traced to evidence |
| [content-repurpose](skills/content-repurpose) | Turns one text into three posts covering every platform: a long read, a regular and a short post |
| [content-image-create](skills/content-image-create) | Draws a picture for a post from its text as a 3D scene or a flat page: cover, diagram, comparison, code card, chart or carousel, as PNG |
| [content-video-create](skills/content-video-create) | Makes a short motion video for a post from its text as a 3D scene or a flat page, rendered frame by frame to wide and vertical MP4, with optional effects or music |
| [content-image-adapt](skills/content-image-adapt) | Adapts one image into a horizontal 16:9 and a vertical 9:16 version for social platforms |
| [wordmark-create](skills/wordmark-create) | Draws a name as a text logo in many kinds of lettering, each a clean SVG, on a numbered gallery page, and narrows the set over rounds of picks |
| [content-publish](skills/content-publish) | Publishes a post batch to the user's own accounts through their live browser, with dedup and scheduling |

## Usage

Skills trigger on intent, so plain requests work. Naming a skill makes the choice deterministic:

- "Use **code-review** on the diff against `main`."
- "**bug-fix** for this error: reproduce first, root cause before any fix — [paste logs]."
- "Audit this repo with **leak-audit** before we open-source it."
- "**humanize-en**: remove the AI voice from this draft."

They also chain: implement → **code-cleanup** → **code-review** before merge. Or: **content-campaign-plan** → review the drafts → **content-publish**.

## Command-only skills

Some skills never start on a matching request and run only when you name them. Each one changes something a wrong guess cannot take back, or costs far more than the request that would have set it off:

- **Rewrites a published history or posts to live accounts**: **git-history-reset**, **git-history-rebuild**, **git-author-rewrite**, **content-publish**.
- **Deletes, probes or edits widely**: **skills-purge**, **pentest**, **dependency-upgrade**, **code-cleanup**.
- **Long or many-session runs**: **performance-optimize**, **code-jury-review**, **code-docs-write**, **git-commit-plan**, **content-campaign-plan**, **social-warmup**, **style-mimic**.

In Claude Code these carry `disable-model-invocation: true`: type `/agent-skills:<skill>` after a plugin install, `/<skill>` after a manual install. A skill that needs one of them says so and leaves the run to you. The field is Claude Code's, not part of the Agent Skills specification, so an agent that does not read it still matches these skills by description; there the confirmation gates inside each skill are what holds.

`scripts/lint.py` fails when this list and the skills' frontmatter disagree, and when a skill tells the agent to start one of them itself.


## Related

- [Silverback](https://github.com/khasky/silverback) — the base, tool-agnostic ruleset every agent imports. Rules keep everyday work in line; skills here handle the jobs you name. Install both.
- [Agent MCP Integrations](https://github.com/khasky/agent-mcp-integrations) — MCP servers that connect agents to browsers, cloud, databases, infra, and domain APIs.
- [Claude Code Token Optimization](https://github.com/khasky/claude-code-token-optimization) — the token-efficiency layer.
- [Claude Code Security Audit](https://github.com/khasky/claude-code-security-audit) — the layered security-audit workflow.

## Contributing

A skill is Markdown that ends with the check proving its claim, and it ships nothing that runs. See [CONTRIBUTING.md](CONTRIBUTING.md) for the format, the rules and the checks CI runs.

## License

Released under the [MIT license](LICENSE). Third-party material is credited in [docs/SOURCES.md](docs/SOURCES.md).
