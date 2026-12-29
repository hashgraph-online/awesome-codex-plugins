# Computer Usage Summary Skill

English | [简体中文](README.zh-CN.md)

[![CI](https://github.com/liuyewang/computer-usage-summary-skill/actions/workflows/test.yml/badge.svg)](https://github.com/liuyewang/computer-usage-summary-skill/actions/workflows/test.yml)
[![skills.sh](https://skills.sh/b/liuyewang/computer-usage-summary-skill)](https://skills.sh/liuyewang/computer-usage-summary-skill/computer-usage-summary)
[![License: MIT](https://img.shields.io/badge/License-MIT-0f766e.svg)](LICENSE)
[![Local first](https://img.shields.io/badge/privacy-local--first-0f766e.svg)](PRIVACY.md)

**See where your time went — processed entirely on your machine.**

A privacy-first agent skill (Codex, Claude Code, or any Agent Skills client) that
turns local [ActivityWatch](https://activitywatch.net/) data into an 11-column
daily time ledger, weekly and monthly reviews, project time attribution, and an
optional Feishu sheet export. Analysis and output happen on your machine:
nothing is uploaded to any server, there is no telemetry and no third-party
request. The only network calls are the local ActivityWatch API
(`127.0.0.1:5600`) and, if you enable it yourself, lark-cli writing the Feishu
sheet you previewed and confirmed.

## What you get

- **Daily / weekly / monthly review** (`--review`): main time investment,
  effective on-duty span with active share, longest continuous block, long-break
  tips, next-day priority — each conclusion backed by numbers.
- **11-column time ledger**: time span, local rule-based gist of the window title
  (cleaned to ≤30 characters; non-browser rows use it when `matter_summary` is
  opted in), duration, basis, evidence, active minutes, switches,
  matched projects, application (dominant foreground app per row), source,
  notes. Browser rows use a ≤30-character
  topic from the page title as 事项 (private `browser_topics` phrase mappings win
  over mechanical shortening); when the topic names one project the row shows
  `标题匹配`, fills matched projects and counts toward attribution, otherwise
  matched projects stay blank and it is not attributed.
- **Project attribution**: your own keyword terms in
  `~/.config/computer-usage-summary/projects.json` map window titles to your
  projects; matched and unmatched minutes are always shown together (non-browser
  rows by title, plus browser rows whose topic hits a project, with a scope note).
- **Optional Orca task attribution**: read-only against the local Orca task store (`orchestration.db`, `mode=ro`); Orca foreground time is mapped to your projects through task windows. With `orca_tasks.show_tasks: true` the daily review adds an `Orca 任务` section (span | status | title, sorted by start) and Orca ledger rows show the classified project; dashboard/waiting time stays in the `Orca（数字CEO）` bucket and is never charged to a project. It also reads each task's executor (agent / model / worktree): the daily review gains an `AI 协作（Orca）` section — dispatches, completed/failed, wall vs. covered time, peak parallelism, by agent, by project (project taken from the worktree path first), plus a you-vs-AI overlap line; `spec`/`result` are never read. An optional **Codex session log** (`codex_tasks`, read-only against `~/.codex/state_5.sqlite` and `thread_history`) adds an `AI 协作（Codex）` section (threads/turns by project — cwd path, then Codex's own project table, then title — failed/interrupted turns, with Orca-relayed, Guardian and subagent threads excluded); no prompts or responses are read and paths never appear in the output. Task titles stay local and never reach the Feishu sheet.
- **Onboarding and self-check**: `--welcome` (zh/en card), `--doctor` (read-only
  preflight: app, API, buckets, freshness, Screen Time readability, config), and
  `--trial` (macOS Screen Time app-level preview without installing ActivityWatch).
- **Keyword history**: `--history --keyword X` gives first-seen and first-active
  dates for any title keyword.
- **Optional Feishu daily sheet**: off by default; the user enables it, and every
  write requires a preview + confirmation + read-back. It never overwrites an
  existing date tab.
- **Optional project evidence**: `--project-root DIR --project DIR` reads reachable
  HEAD commits and dated progress headings from authorized folders only.

## Install

### SkillHub (Chinese platform)

https://scys.com/skillhub/skills/skl_computer-usage-summary

### skills.sh / any Agent Skills client

```bash
npx skills add https://github.com/liuyewang/computer-usage-summary-skill --skill computer-usage-summary
```

Or copy / symlink the skill folder into your client's skills directory, e.g. for
Codex:

```bash
ln -s /absolute/path/to/computer-usage-summary-skill/skills/computer-usage-summary \
  ~/.codex/skills/computer-usage-summary
```

Codex built-in installer:

```text
$skill-installer install https://github.com/liuyewang/computer-usage-summary-skill/tree/main/skills/computer-usage-summary
```

Codex plugin marketplace (the repository ships a minimal plugin manifest that
exposes `skills/` — this is what HOL Registry, Awesome Codex Plugins and
codex-harness index):

```bash
codex plugin marketplace add https://github.com/liuyewang/computer-usage-summary-skill
codex plugin add computer-usage-summary-skill
```

Start a new agent session after installing so the skill metadata is discovered.
Also listed or mirrored: skills.sh, ClawHub
(`npx clawhub@latest install @liuyewang/computer-usage-summary`), LobeHub
(https://lobehub.com/skills/liuyewang-computer-usage-summary-skill), Cursor
Directory, HOL Registry, SkillsMP, Awesome Codex Plugins and codex-harness.
Mirrors pick up the latest `main` automatically; ClawHub and LobeHub releases
are pushed by the maintainer.

### Requirements

- Python 3.9+ (standard library only; on Windows also install timezone data:
  `pip install -r requirements.txt`, which pins `tzdata`)
- ActivityWatch running locally with only the window and AFK watchers enabled.
  Pinned release **v0.14.4** (macOS: verify SHA256 before opening):

```bash
# Apple Silicon
curl -fLO https://github.com/ActivityWatch/activitywatch/releases/download/v0.14.4/activitywatch-v0.14.4-macos-arm64.dmg
echo "a155559a68db6d696f3f0c0969802d276713413959d445985e383ffabe923f4e  activitywatch-v0.14.4-macos-arm64.dmg" | shasum -a 256 -c -

# Intel
curl -fLO https://github.com/ActivityWatch/activitywatch/releases/download/v0.14.4/activitywatch-v0.14.4-macos-x86_64.dmg
echo "45864bb326398e1f8c544c9279c48c2923927458cf3b196cadc06c31b0588980  activitywatch-v0.14.4-macos-x86_64.dmg" | shasum -a 256 -c -
```

Windows / Linux: download the v0.14.4 package for your OS from
https://github.com/ActivityWatch/activitywatch/releases/tag/v0.14.4 and keep
only the window and AFK watchers running. Step-by-step guides (English first,
中文在后): [references/setup.md](skills/computer-usage-summary/references/setup.md).

## Quick start

```bash
cd skills/computer-usage-summary

python3 scripts/activitywatch_summary.py --welcome        # onboarding card (add --lang en for English)
python3 scripts/activitywatch_summary.py --doctor         # read-only self-check + next step
python3 scripts/activitywatch_summary.py --review --date today
python3 scripts/activitywatch_summary.py --review --period week
python3 scripts/activitywatch_summary.py --review --period month --format json
python3 scripts/activitywatch_summary.py --history --keyword "YourKeyword"
```

In an agent session you can just ask: “Summarize what I did today” or
“帮我生成本周的电脑使用复盘”. The skill replies in your language.

`--output FILE` writes only inside the current directory (or a directory given
with `--output-root DIR`), resolves symlinks, and refuses to overwrite existing
files.

## Privacy

Read [PRIVACY.md](PRIVACY.md). In short: analysis and output happen on your
machine — nothing is uploaded to any server, with no telemetry and no
third-party request; the only network calls are the local `127.0.0.1`
ActivityWatch API and, after you enable it, lark-cli writing the Feishu sheet
you previewed and confirmed. The sheet contains the cleaned title summary (≤30
characters), dominant app name, and derived activity and project labels; titles
with URLs, tokens or login words display as `[已隐藏]`; raw window titles and
full URLs are never exported verbatim.

## Limitations

- Only periods when ActivityWatch was running; untracked time is listed
  separately and never counted as slacking.
- Foreground windows only — not background tabs, browser history or chat logs.
- Project attribution is keyword matching and incomplete (matched and unmatched
  minutes are both shown); Orca attribution needs your own `orca_tasks` and
  `project_terms` keywords.
- The Screen Time trial is macOS-only and app-level only (no titles, AFK,
  switches or project attribution).
- macOS is the verified platform (Screen Time trial, Accessibility permission);
  scripts are cross-platform but Windows / Linux setup is best-effort.

## Development

```bash
python3 -m unittest discover -s tests
```

The entry point `skills/computer-usage-summary/scripts/activitywatch_summary.py`
is a compatibility wrapper around `summary_core/` (standard library only).
CI runs the suite on Ubuntu, macOS and Windows with Python 3.9 and 3.12.
Maintainer notes live in
[references/maintenance.md](skills/computer-usage-summary/references/maintenance.md).

## Docs

- [README.zh-CN.md](README.zh-CN.md) — 中文说明
- [docs/CHANGELOG.md](docs/CHANGELOG.md) — release notes
- [PRIVACY.md](PRIVACY.md) · [ROADMAP.md](ROADMAP.md) · [SUPPORT.md](SUPPORT.md) · [CONTRIBUTING.md](CONTRIBUTING.md)
- [Landing page](https://liuyewang.github.io/computer-usage-summary-skill/)
- Skill docs: [setup](skills/computer-usage-summary/references/setup.md) · [Feishu export](skills/computer-usage-summary/references/feishu.md)

## License

[MIT](LICENSE)
