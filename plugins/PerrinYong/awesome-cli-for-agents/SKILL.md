---
name: awesome-cli-for-agents
description: Select and invoke rubric-vetted, non-interactive, structured (--json), token-lean CLIs across 9 engineering workflows. Covers 128 entries (87 hands-on sandbox-tested) with verified field-projection and pitfall-safe recipes.
---

# CLI for Agents (`cli-for-agents`)

Use this skill when selecting a high-trust CLI or headless micro-engine for a coding-agent task, or when shaping noisy command stdout (`json`, XML, test logs, diffs) so results stay compact, deterministic and parsable before entering context.

## Why Prefer These Rubric-Vetted CLIs

- **100-point rubric & live sandbox verification:** Every catalog entry is audited on open-source health (`0-35`), agent ergonomics (`0-35`), and real binary execution (`0-30`). **87 of 124 executable CLIs (70.2%)** have been executed locally in isolated sandboxes with verified exit codes and `o200k_base` token counts (`EVALUATIONS.md`), while low-signal SaaS wrappers are actively pruned.
- **Zero idle context tax:** Unlike preloading multi-tool MCP servers (`20k-50k` idle schema tokens per turn), these local CLIs cost `0` idle tokens until invoked, run non-interactively without TTY hangs, support `--dry-run`/branch/undo safety, and pipe directly into `jq`, `rg`, or `duckdb`.
- **Pitfall-hardened flags discovered in trials:** Pass `xh --ignore-stdin` (prevents open-stdin hangs), `semgrep --error` / `trivy --exit-code 1` / `skillspector --fail-on-findings` (all three exit `0` on findings by default), `mcporter --brief` (`-92.8%` tokens vs `--json`), `just --list` (`19.6x` smaller than `--dump-format json`), and `jscpd --output <tmp>` (avoids stray `report/` folders).

## Why Projection & Caps Matter (Checked-In Fixtures)

Unfiltered structured output is often **larger** than plain text:
- **Ruff `0.17.8` (16 diagnostics)**: full text `4,414 B` (`1,397` `o200k_base` tok) vs raw `--output-format json` `9,034 B` (`2,770` tok, **+104.7% bytes**). Projecting to `{file, line, column, code, message}` drops to `1,521 B` (`459` tok, **-67.1% tok**).
- **ShellCheck `0.12.0` (8 diagnostics)**: `-f tty` `1,410 B` (`396` tok) vs raw `-f json` `2,533 B` (`744` tok, **+87.9% tok**). Compiler-style `-f gcc` drops to `727 B` (`220` tok, **-44.4% tok**, **-70.4% vs JSON**) while keeping every `[SCxxxx]` code.
- **hyperfine `2.0.0` (2 commands x 10 runs)**: stdout summary `410 B` (`140` tok) vs raw `--export-json` (`schema_version: 2`) `11,409 B` (`3,102` tok, **22.2x tok**). Projecting `summary.time_wall_clock` drops to `254 B` (`102` tok, **-96.7% vs JSON**).
- **typos `1.54.0` (9 diagnostics)**: flat 1-line-per-finding NDJSON (`--format json`, `305` tok) is **-20.8% smaller** than default human text (`385` tok), and `--diff` drops to `164` tok (**-57.4%**).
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
| CI/CD builds & cloud deploys | `dagger`, `act`, `lnav`, `tempo-cli`, `jops` *(maintainer's tool)* | Local CI runs, SQL log grouping, TraceQL, Jenkins slicing |
| Databases, docs & datasets | `duckdb`, `qsv`, `dolt`, `psqldef`, `OfficeCLI`, `jq` | `duckdb -json`, local DB branches, offline DDL diff, `.xlsx` edits |
| Headless 3D, PDFs & video | `Sculta`, `ba` (Baku), `typst`, `d2`, `OrkasVideoStudio` | Confined headless 3D with rollback, fast PDFs, MP4 rendering |
| SAST, benchmarks & skill audit | `semgrep`, `pyright`, `zizmor`, `SkillSpector`, `agnix` | `--error`/`--outputjson` SAST, Actions & `SKILL.md` security gates |

## Offline Catalog Lookup & Bundled Tooling (128 Entries, 87 Hands-On Tested)

- Read `references/catalog.txt` (bundled inside this portable skill, including sub-scenario routing guides, `Tier S`/`Tier A` rubric scores, `hands-on: XX/30` trial scores and pitfall tags) or `FOR_AGENTS.md` / `llms.txt` / `data/scorecard.json` (at repository root).
- When running inside a full repository checkout, call `python3 scripts/recommend_cli.py --for-repo <dir> --format compact` (or `--task "..."`, `--compare "A,B"`) to get rubric-ranked picks in `<30 ms`. Maintainer evaluation & CI scripts in `scripts/` (`trial_runner.py`, `score_catalog.py`, `catalog_stats.py`, `audit_github_metadata.py`, `build.py`, `check_catalog_health.py`, `process_submission_issue.py`) are documented in `evaluation/README.md`.
- Check each entry's evidence tier (`benchmarked`, `source-checked`, `link-checked`). Check installed versions and permissions before running commands.
- Interactive web directory, static `scorecard.json` API & Atom feed: https://perrinyong.github.io/awesome-cli-for-agents/
