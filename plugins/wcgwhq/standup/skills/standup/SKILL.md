---
name: standup
description: Writes the user's standup update, what they and their coding agents did, from git commits and agent sessions, with token usage and an estimated cost, for today, a week, a month or any date range. Use when the user says "standup", "write my standup update", "what have we done today", "what have you worked on today", "what did I work on this week", "what did we ship this month", asks for an EOD, an EOW, a daily summary or a week recap, or asks "how many tokens did we use". Also prints their year as Wrapped posters when they ask for their wrapped ("standup wrapped", "wrapped 2026", "print my year") or what they worked on this year or in a given year, and sums up their year by project, company and month for a yearly or performance review. Works on a git branch, a worktree path or a predefined named unit. Reads Claude Code, Codex, Grok, Claude Cowork, Gemini CLI, opencode, Cursor and Antigravity, including work run in orchestrator worktrees (T3 Code, Superconductor, Conductor and others). Personal projects the user lists are kept separate from the work totals. Designed to run cold in a fresh session with no prior chat context.
argument-hint: "[today | yesterday | this week | last week | this month | wrapped] [unit] [voice]"
allowed-tools: mcp__plugin_standup_standup__standup_report, mcp__plugin_standup_standup__standup_check, mcp__plugin_standup_standup__standup_view, mcp__plugin_standup_standup__standup_wrapped, mcp__plugin_standup_standup__standup_year, Bash(python3 ${CLAUDE_SKILL_DIR}/standup.py *), Bash(python3 ${CLAUDE_SKILL_DIR}/standup.py), Bash(python3 ${CLAUDE_SKILL_DIR}/standup_week.py *), Bash(python3 ${CLAUDE_SKILL_DIR}/standup_week.py), Bash(python3 ${CLAUDE_SKILL_DIR}/standup_mcp.py --view *), Bash(python3 ${CLAUDE_SKILL_DIR}/standup_wrapped.py *), Bash(python3 ${CLAUDE_SKILL_DIR}/standup_wrapped.py), Bash(python3 ${CLAUDE_SKILL_DIR}/standup_year.py *), Bash(python3 ${CLAUDE_SKILL_DIR}/standup_year.py)
---

# Standup

## Which report

| The user means | Do this |
| --- | --- |
| Today, yesterday, one named day, or no period at all | This file (`standup.py`) |
| This week, last week, a month, or a range of dates | Read `week.md` (`standup_week.py`) |
| A yearly or performance review | Read `year.md` (`standup_year.py`) |
| Wrapped: "standup wrapped", "my wrapped", "wrapped 2026", "print my year", a wrapped of their year, what they worked on this year or in a year ("what did I work on in 2026") | Read `year.md` and name the work first. Then: have the MCP tool `standup_wrapped`? Call it (`args`: `--unit`, `--since`, `--until` only when named); apps that show its view may play the posters in the chat. Never say they're on screen; if the user says they don't see them, or the tools' names start with `mcp__remote-devices__`, call it with `open: true` to open them in the browser. No tool: `python3 ${CLAUDE_SKILL_DIR}/standup_mcp.py --view wrapped` (same args) plays them in the browser; if that fails, `python3 ${CLAUDE_SKILL_DIR}/standup_wrapped.py` writes them to one HTML file and opens it. Say what it found in one line, and the file's path when there is one. No update, no report; asked what they worked on, answer in two or three lines under it. A past year: `--since`, `--until`. |

No period named → today. Do not ask. Flags and collectors: `standup.py --help` / `--check`.

Asked what Standup can do (or `help`) → five lines at most: the periods, their units from `~/.claude/standup/units.json`, the voices, and one example to try.

## How to run

Have the Standup MCP tool `standup_report`? Use it, not the scripts: `period` `day` (`week` for `week.md`), `args` the same flags, always with `--unit <name>`, or `--path` and the current folder when no unit fits. It reads the same data, and apps that show its report view draw it as cards. Its `settings` holds `style_base`, `style`, `setup`, `voice` (their default) and `own_voices`.

No tool: run the script. `${CLAUDE_SKILL_DIR}` is this folder. Prefer `--json`.

```bash
python3 ${CLAUDE_SKILL_DIR}/standup.py --json
python3 ${CLAUDE_SKILL_DIR}/standup.py --unit my-app --json
python3 ${CLAUDE_SKILL_DIR}/standup.py --since 2026-06-10 --until 2026-06-16 --json
```

Usual request "everything today" → `--unit work` when defined. Branch/project → `--branch` / `--unit`. "last 7 days" → `--days 7`. Week/month/range → `week.md`.

### Sandbox (Cowork etc.)

If home is not `/Users/…` or `/home/…`, the tools run on the user's machine and your shell doesn't: `--path`/`--unit` as real paths, `standup_check` for setup, feedback saved with `standup_remember`, not a file edit, the cards with `standup_view`, Wrapped with `standup_wrapped`. Never run the scripts there. If the tools are missing there, say sessions/tokens/cost cannot be read; never present that report as complete.

### Date window (verify before reporting)

Resolve weekdays to `YYYY-MM-DD`, then confirm with `date` (macOS `date -j -f "%Y-%m-%d" DATE "+%A %Y-%m-%d"`; Linux `date -d DATE "+%A %Y-%m-%d"`). Recompute every time. Title: `Standup EOD <Weekday>, <Month> <ordinal>, <year>` — weekday and date must agree.

### First run

`--check` when unset; `--init` only if the user agrees (never overwrites).

`settings.setup.done` false (no tool: no `setup_done` in `config.json`) → after this first update, ask once, four questions: where they post it (Slack, Teams, Google Chat, Email, WhatsApp, Discord, plain text), who reads it (team, boss, just them), their voice, which of this report's projects are personal. Ask with your question tool when you have one. Save the answers with `standup_setup` (no tool: `standup.py --setup '<json>'`, same keys). Where the cards open, in the app or the browser, they ask instead: don't.

## Write the update

From commits + `worked_on` + `activity`: projects first, a few work items under each (not one bullet per commit). Own words only—never paste asks/replies. Uncommitted/`activity` work = in progress, not shipped. A commit's `agent` made it with you (`by_agent`: alone); `agent_prs` are pull requests agents opened elsewhere (cloud, a server): their work too. Personal/`group` stay in their sections. Token headline: output + fresh input, grand total mostly cache reads; name only `contributed`; sources in `estimated` are estimates. Cost ≈ list prices as of `prices_as_of`; call out `unpriced`. Follow `style.example.md` (`settings.style_base`) and the user's `style.md` (`settings.style`) on top of it; where they differ, `style.md` wins (Slack markup → `style.slack-markup.example.md`). `setup.audience` team or boss → no token or cost numbers; me → numbers welcome.

## Voices and feedback

Voices in `voices/` (or `~/.claude/standup/voices/`) change wording only when named or set in `config.json`. Facts, order, and the dated title stay literal. Save lasting preferences under `## Learned from feedback` in `style.md`.

## After

Before showing the update, call `standup_report` once more with the same `period` and `args` and `update` set to what you wrote, by voice (`{"plain": "…"}`). It reuses the report, so nothing is read again. It checks the text against the style: fix what it lists and call again. Where the app shows the report view, the cards then show the update. No tool: pipe the update to `standup.py --lint` with the report's `--since`/`--until`; it prints what to fix.

Never say the cards are on screen: an app can claim the view and not show it. Once the update passes, open the cards in the browser with `standup_view` (same `period`, `args` and `update`) when:
- the `note` doesn't mention the report view;
- the Standup tools reach the user's computer through another device (their names start with `mcp__remote-devices__`, as in a claude.ai chat linked to the Claude app);
- the user says they don't see the cards.

No tools at all: `python3 ${CLAUDE_SKILL_DIR}/standup_mcp.py --view <period> <args> --updates -`, the update as JSON by voice on stdin. Both check the update and return the link at once. Say in one line that the cards are open in the browser.

Numbers the update leaves out on purpose (a `style.md` rule): when the `note` mentions the report view, say nothing about them, not even that the cards show them. Elsewhere, at most one plain sentence, like `Left out of the update: 14 commits and about $301 of agent work at list prices.` Never cache reads, fresh input or call counts there.

One "Try next" line outside the paste, unless they asked for the update only.

`unread` in a report (or "Left out:" from a tool) → one line outside the paste: what was left out, and its `install`, a command or a page. Run the command only if the user says yes, then run the report again.
