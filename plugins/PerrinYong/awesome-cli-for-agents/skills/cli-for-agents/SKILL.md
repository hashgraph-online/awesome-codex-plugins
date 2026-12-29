---
name: cli-for-agents
description: Select and invoke structured (--json), non-interactive, token-lean CLI tools and headless micro-engines from a verified catalog of 96 tools across 9 engineering workflows.
---

# CLI for Agents (`cli-for-agents`)

Use this skill when selecting, installing, or invoking command-line tools for coding-agent tasks (codebase search, shell output reduction, headless browsing, parallel Git worktrees, CI/CD diagnosis, data/document edits, headless 3D/diagrams, or static verification).

## Five Invocation Rules for Agent-First CLIs

1. **Request structured stdout first**: Pass `--json`, `--output json`, `--format sarif`, or `--jq <expr>` rather than scraping human ASCII tables with regex.
2. **Guarantee non-interactive execution**: Supply `--yes`, `--no-input`, or environment flags (`CI=1`, `GIT_PAGER=cat`, `NO_COLOR=1`) so commands never block on a TTY prompt or pager.
3. **Bound output before it enters context**: Combine field selectors (`gh ... --json number,title`), byte/line caps (`--max-bytes`, `--limit`), AXTree refs (`agent-browser`), or output compressors (`rtk`, `tokenjuice`).
4. **Rehearse mutations and check exit codes**: Prefer `--dry-run`, `plan` subcommands, transactional snapshots (`Sculta`, `ba`, `jj undo`), and explicit exit-code checks over blind retries.
5. **Discover flags lazily**: Run `<binary> <subcommand> --help` only for the active task instead of preloading multi-tool schemas.

## Quick-Pick Routing by Workflow

| Workflow | First-Choice CLIs | Key Flag / Mechanism |
| :--- | :--- | :--- |
| Shell & test log compaction | `rtk`, `tokenjuice`, `context-mode`, `jc` | Compacts build/test logs or converts classic Unix stdout to JSON |
| Codebase sizing, AST & graphs | `tokei`, `ripgrep`, `ast-grep`, `graphify`, `repomix` | `tokei --output json`, `rg --json`, Tree-sitter AST rewrites |
| Headless browser & web data | `agent-browser`, `Lightpanda`, `shot-scraper`, `trafilatura` | Compact AXTree `@eN` refs, fast CDP, JS DOM JSON extraction |
| Parallel Git worktrees & VCS | `worktrunk` (`wt`), `jj`, `gh`, `glab`, `difft` | Isolated worktrees for parallel agents, `jj undo`, `gh --json` |
| CI/CD builds & cloud deploys | `jops`, `dagger`, `act`, `wrangler`, `flyctl` | Jenkins queue/log slicing (`jops`), local CI runs, JSON deploy logs |
| Databases, docs & datasets | `duckdb`, `qsv`, `leviathan`, `OfficeCLI`, `gws`, `jq` | `duckdb -json`, ranked dataset cards, headless `.docx`/`.xlsx` edits |
| Headless 3D, PDFs & UI checks | `Sculta`, `ba` (Baku), `typst`, `d2`, `profilecraft` | Confined headless 3D with rollback, fast PDFs, 4-viewport checks |
| SAST, benchmarks & skill audit | `semgrep`, `hyperfine`, `SkillSpector`, `agnix`, `hurl` | `--sarif`/`--json` SAST, `--export-json` timings, `SKILL.md` audits |

## Full Catalog Lookup (96 Verified Tools)

- Read `references/catalog.txt` (bundled inside this portable skill) or `llms.txt` / `data/catalog.json` (at repository root) to filter all verified CLIs offline by `language` and `traits` (`json`, `non-interactive`, `token-lean`, `headless`, `dry-run`, `skill-md`, `single-binary`).
- Interactive web directory & Atom feed: https://perrinyong.github.io/awesome-cli-for-agents/
