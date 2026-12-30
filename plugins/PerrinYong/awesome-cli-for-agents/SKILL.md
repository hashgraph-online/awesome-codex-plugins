---
name: cli-for-agents
description: Choose non-interactive, structured-output CLIs and apply field projection and output-cap recipes across 9 coding-agent workflows (backed by a link-checked catalog of 96 tools).
---

# CLI for Agents (`cli-for-agents`)

Use this skill when selecting a CLI for a coding-agent task or shaping noisy command stdout (`json`, XML, test logs, diffs) so results stay compact and parsable before entering context.

## Why Projection & Caps Matter (Checked-In Fixtures)

Unfiltered structured output is often **larger** than plain text:
- **Ruff `0.17.8` (16 diagnostics)**: full text `4,414 B` (`1,397` `o200k_base` tok) vs raw `--output-format json` `9,034 B` (`2,770` tok, **+104.7% bytes**). Projecting to `{file, line, column, code, message}` drops to `1,521 B` (`459` tok, **-67.1% tok**).
- **pytest `8.3.4` (13 tests, 2 fail)**: `-v` text `2,829 B` (`651` tok) vs `--junitxml` `2,633 B` (`710` tok, **+9.1% tok**). Failure-only JSON drops to `400 B` (`120` tok, **-81.6% tok**).
- **`git log` (15 commits)**: default `4,771 B` (`1,418` tok) vs full-field JSONL `4,901 B` (`1,454` tok, **+2.5% tok**). Plain `--oneline` drops to `980 B` (`256` tok, **-81.9% tok**), beating even minimal projected JSONL (`1,310 B` / `348` tok).

## Copy-Paste Projection & Non-Interactive Recipes

```bash
# GitHub: request only needed fields, never scrape padded ASCII tables
gh pr list --limit 20 --json number,title,state --jq '.[] | {number,title,state}'

# Git history: plain --oneline beats JSONL when fields are fixed
git --no-pager log -n 15 --oneline

# Code search: cap matches and avoid ANSI/pager noise
rg --no-heading --line-number --max-count 5 --max-columns 200 "pattern" path/

# Lint (Ruff): project diagnostics and fail if Ruff or jq fails (Bash)
(set -o pipefail; ruff check --output-format json . | jq -c '[.[] | {file:.filename,line:.location.row,col:.location.column,code,message}]')

# Tests (pytest): drop passing test lines and shorten tracebacks
pytest -q --tb=short --no-header -p no:cacheprovider

# JSON / CSV / Parquet slicing: aggregate outside context with jq or duckdb
duckdb -json -c "SELECT col, count(*) AS n FROM 'data.parquet' GROUP BY 1 ORDER BY 2 DESC LIMIT 10"
```

## Five Execution Rules

1. **Project fields explicitly**: Prefer `--json f1,f2`, `--select`, or `| jq` over raw unfiltered JSON/XML dumps.
2. **Bound stdout predictably**: Pass `--limit`, `--max-count`, `--tail N`, or `head`/`--max-bytes` and preserve truncation awareness.
3. **Force non-interactive mode**: Pass `--yes`, `--no-input`, `CI=1`, `GIT_PAGER=cat`, `NO_COLOR=1` so shells never block on TTY prompts.
4. **Rehearse mutations & check exit codes**: Prefer `--dry-run`, `plan` modes, or undoable snapshots (`jj undo`, `Sculta`, `ba`) before mutating state.
5. **Inspect `--help` lazily**: Read `<binary> <subcommand> --help` only for the active step.

## Representative CLIs by Workflow

| Workflow | Representative CLIs | Key Flag / Mechanism |
| :--- | :--- | :--- |
| Shell & test log compaction | `rtk`, `tokenjuice`, `context-mode`, `jc` | Compacts build/test logs or converts classic Unix stdout to JSON |
| Codebase sizing, AST & graphs | `tokei`, `ripgrep`, `ast-grep`, `graphify`, `repomix` | `tokei --output json`, `rg --json`, Tree-sitter AST rewrites |
| Headless browser & web data | `agent-browser`, `Lightpanda`, `shot-scraper`, `trafilatura` | Compact AXTree `@eN` refs, fast CDP, JS DOM JSON extraction |
| Parallel Git worktrees & VCS | `worktrunk` (`wt`), `jj`, `gh`, `glab`, `difft` | Isolated worktrees for parallel agents, `jj undo`, `gh --json` |
| CI/CD builds & cloud deploys | `dagger`, `act`, `wrangler`, `flyctl`, `jops` *(maintainer's tool)* | Local CI runs, JSON deploy logs, Jenkins queue/log slicing |
| Databases, docs & datasets | `duckdb`, `qsv`, `leviathan`, `OfficeCLI`, `gws`, `jq` | `duckdb -json`, ranked dataset cards, headless `.docx`/`.xlsx` edits |
| Headless 3D, PDFs & video | `Sculta`, `ba` (Baku), `typst`, `d2`, `OrkasVideoStudio` | Confined headless 3D with rollback, fast PDFs, MP4 rendering |
| SAST, benchmarks & skill audit | `semgrep`, `hyperfine`, `SkillSpector`, `agnix`, `hurl` | `--sarif`/`--json` SAST, `--export-json` timings, `SKILL.md` audits |

## Offline Catalog Lookup (96 Link-Checked Entries)

- Read `references/catalog.txt` (bundled inside this portable skill) or `llms.txt` / `data/catalog.json` (at repository root) to filter entries offline by `language` and `traits` (`json`, `non-interactive`, `token-lean`, `headless`, `dry-run`, `skill-md`, `single-binary`).
- *Verification scope*: Links, non-archived status, and license/flag metadata are audited; runtime benchmarks apply only where fixtures exist in `benchmarks/RESULTS.md`.
- Interactive web directory & Atom feed: https://perrinyong.github.io/awesome-cli-for-agents/
