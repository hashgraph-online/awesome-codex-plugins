# standup

New here? The [repository front page](../README.md) shows what a report looks like, and the [docs](https://standup.wcgw.fun/docs/) list every command. This page is the reference.

An agent skill that answers "what did my agents and I do today, and what did it cost?"

They run in Claude Code as a plugin, and in any agent that reads the open
SKILL.md format (Codex, Cursor, Gemini CLI, opencode).

One skill, **standup**. Ask for a day and it writes the day; ask for a week, a month or a range and it writes that, day by day.

In the Claude app, Codex in the ChatGPT app and T3 Code the report also opens in the chat as [an app](#the-app); in a terminal, the agent opens it in your browser.

Each report combines:

1. **Commits** from `git log`, filtered by branch, author and date.
2. **Agent usage** for the same work, read from each agent's local files. Work
   run in a worktree (T3 Code, Superconductor, Conductor or any other tool) is
   attributed to its real repo.
3. **What was worked on**: what you asked in each agent session and the agent's
   last answer to it, from Claude Code, Cowork, Codex and opencode. This is how the
   update covers research, decisions and work not committed yet. A long window is
   trimmed to fit: fewer asks per session and shorter text.

| Agent | What is read |
| --- | --- |
| Claude Code, Claude Cowork | Tokens and estimated cost |
| Codex CLI | Tokens and estimated cost |
| Grok CLI | Tokens and estimated cost, from each session's folder |
| Gemini CLI | Tokens and estimated cost |
| opencode | Tokens and estimated cost for the models in the price table (see Cost) |
| Cursor | Agent runs (its CLI and SDK, as T3 Code drives them): tokens and estimated cost. Editor chats: output tokens estimated from the text, as Cursor keeps no counts for them |
| Antigravity | Tokens, model and estimated cost, from every store (the app, its CLI, T3 Code) |
| Copilot CLI, Droid, Kiro, Windsurf, Qwen | Not read yet |

Commits come from git, so the list of what shipped covers every agent, read or not.
A commit an agent made alone (Claude, Cursor, Codex, Copilot, Jules, Devin) counts
as yours in a repo only you commit to, and each commit says which agent helped.
With `"github": true`, the report also lists the pull requests agents opened for
you, from wherever they ran: Claude on the web, Codex or Cursor in the cloud, a bot
on your own server.

Everything is read from files on your machine, and the scripts open no network
connection unless you turn on GitHub. See "What leaves your machine" for what the report itself contains.

## Requirements

- Python 3.9+ and git. No packages to install.
- macOS or Linux. Cowork usage is read on macOS only.

## Install

One repository installs everywhere: it carries the manifest each agent looks for. The plugin is the `plugin/` folder of that repository.

| Agent | Install |
| --- | --- |
| [Claude Code](https://standup.wcgw.fun/claude-code/) | `/plugin install standup --marketplace wcgwhq/standup` (2.1.275 or later). Added Standup in the Claude app or Cowork? Claude Code already has it; skip this. |
| [Codex](https://standup.wcgw.fun/codex/) | `codex plugin marketplace add wcgwhq/standup` then `codex plugin add standup@standup` |
| [Cursor](https://standup.wcgw.fun/cursor/) | `cursor-agent plugin marketplace add https://github.com/wcgwhq/standup`, then turn Standup on under Plugins |
| [Gemini CLI](https://standup.wcgw.fun/gemini-cli/) | `gemini extensions install https://github.com/wcgwhq/standup` |
| [Grok](https://standup.wcgw.fun/grok/) | `grok plugin install wcgwhq/standup#plugin --trust` |
| opencode, and any agent that reads `SKILL.md` folders | `git clone https://github.com/wcgwhq/standup ~/standup`, then copy the `plugin/skills/standup` folder into `~/.config/opencode/skills/` (opencode) or `~/.agents/skills/` |

Then say "write my standup update".

To try it from a local checkout without installing:

```bash
claude --plugin-dir /path/to/standup/plugin
```

## Use

Ask in plain words ("write my standup update", "what have we done today?"), or in Claude Code call the skill directly:

```
/standup:standup
```

It ends each update with three things to try next.

- "Write my standup update" → current folder, current branch, today. "EOD for today" does the same.
- "What did I ship this week?" → the current week.
- "EOW for last week across all my repos" → needs a `work` unit, see below.

## Configure (optional)

All settings live in `~/.claude/standup/`. With none of them, the skill
report on the folder and branch you are in.

| File | What it does |
| --- | --- |
| `projects.json` | What each folder is called in Wrapped and in your year: project, company, initiative and kind of work, and the names to black out. Your agent writes it. |
| `units.json` | Named targets for `--unit <name>`: a repo, a branch, or a folder of repos. Start from `skills/standup/units.example.json`. |
| `config.json` | `dev_roots` (where your repos live), `groups` (named sets of repos, each reported separately), `personal` (repo names kept out of the totals), `worktree_roots`, `oneshot_roots`, `agents` (how your own agents sign commits and branches), `github` (`true` to list agents' pull requests), and the setup answers: `paste_app`, `audience` (`team`, `boss` or `me`), `voice`. |
| (first run) | `python3 plugin/skills/standup/standup.py --check` shows your code folders, the email commits are matched on and which agents have data. `--init` writes the three files below and never overwrites one. |
| `style.md` | What you change or add to the built-in style (`skills/standup/style.example.md`, which always applies; yours wins where they differ). When you correct an update ("shorter", "never mention sign-ins"), the skill adds a dated line under `## Learned from feedback` and tells you; "forget that" removes it. |
| (Slack markup) | Say "with Slack markup" for bold names, identifiers in inline code and, when you ask for the numbers, a code block. It needs Slack's "Format messages with markup" setting. To make it your default, start `style.md` from `skills/standup/style.slack-markup.example.md`. |
| `voices/<name>.md` | Your own writing voices. Built in: `pirate`, `genz`, `corporate`, `one-liner`, `observational`. Ask for one ("eod in pirate voice") or set `"voice"` in `config.json`. Facts and numbers never change, only the wording. |
| `pricing.json` | USD per 1M tokens, per model. Adds to and overrides the built-in table. |

Example `config.json`:

```json
{
  "dev_roots": ["~/code"],
  "groups": {
    "consulting": ["acme-site", "beta-api"],
    "side": ["my-blog"]
  },
  "personal": ["my-journal"],
  "agents": {"Hermes": {"authors": ["hermes@my-server"], "branches": ["hermes/"]}},
  "github": true
}
```

### Several projects at once

Point a unit at the folder that holds all your repos and one report covers every
one of them. With `groups`, the report is split per group: repos in no group are
`work`, each named group gets its own commits, tokens and cost, and `personal`
repos stay out of the totals. An update for one group never includes another's work.

## About the numbers

- **Tokens are attributed by folder, branch and day, not by commit.** They
  include exploration that produced no commit.
- **Cost is an estimate at API list prices.** On a subscription plan there is
  no per-token charge. See Cost for which models are priced.
- **Codex, Grok, Gemini CLI, opencode, Cursor and Antigravity record no branch**, so their usage
  matches by folder and day.
- **Cursor's editor chats are estimated**: about 4 characters of what the agent
  wrote to a token, output only. The report says how much is estimated.
- **A task one agent hands another is not your ask.** When T3 Code delegates
  to Cursor, Antigravity or Grok, that session's minutes and tokens count, its
  prompts do not count as yours. The same goes for Codex automations and subagents.
- **Codex compresses finished sessions** (`.jsonl.zst`). Standup opens them with
  Python 3.14 or later, wherever one is installed, or the `zstd` command. With
  neither, the report says how many it left out and what to install.
- **History is only as long as your transcripts.** Claude Code deletes
  transcripts after 30 days unless you raise `cleanupPeriodDays` in
  `~/.claude/settings.json`.

## Day, week, month

| Ask for | Runs |
| --- | --- |
| today, yesterday, a named day | `standup.py` (`--since` / `--until`) |
| this week, last week | `standup_week.py` (`--week-offset -1`) |
| this month, last month, October | `standup_week.py --month`, `--month last`, `--month 2026-10` |
| any range | `standup_week.py --since 2026-10-06 --until 2026-10-19` |

## What it checks

- A commit counts on the day it was written (author date), so a rebase or an amend does not move it.
- One model reply is counted once, however many transcript lines Claude Code wrote for it.
- A project with agent sessions and no commit is listed with its changed files, not dropped.
- A date that is not a date, or a range that ends before it starts, stops with a message saying what to type.
- "Every branch" means local and remote branches. Stashes and tool-private refs (agent checkpoints) are not commits and are left out.
- Keys, tokens and passwords pasted into a prompt or a commit message are replaced with `[secret]` as they are read, so no report, poster or agent sees them.
- A typo in `config.json`, `units.json` or `pricing.json` stops the run with the line number. It is never read as an empty file.

## Cost

The estimate uses each vendor's API list price, standard tier, one row per model,
as read on the date the report prints. On a subscription you pay none of it per token.

For a year, an agent's prompts whose logs are gone (Claude Code keeps the prompts in
`history.jsonl` after it deletes the transcripts) are priced at that agent's own cost a
prompt, or at the year's when it logged fewer than 10. Wrapped's last poster says how much
was in the logs and how much was added.

Priced out of the box:

| Vendor | Models |
| --- | --- |
| Anthropic | Fable, Mythos, Opus, Sonnet and Haiku, 4.5 and later |
| OpenAI | GPT-6 Sol, Astra, Terra and Luna (Codex) |
| Google | Gemini 4, 3.1, 3 and 2.5 (Gemini CLI, Antigravity) |
| xAI | Grok 4.5 to 4.7, with Fast and 500k context (Grok, Cursor) |
| Cursor | Composer 2.5. Auto is priced as Composer 2.5, because Cursor bills Auto as its own model and does not record which model served it. |

Thinking levels and provider prefixes (`gemini-4-neon-high`, `google/…`, Grok
Build's `grok-4.7-build`) are priced as their model. Long-prompt surcharges
(Gemini 3.1 Pro and Grok above 200k tokens, GPT above 272k) are left out, because
the logs do not say how long each prompt was, so those rows can run low.

A model with no row is **unpriced**: its tokens are counted and its cost is left out,
and the report says which. Antigravity conversations that record no model are
unpriced for that reason. To price a model, or to use your own rates, add a row to
`~/.claude/standup/pricing.json`:

```json
{ "kimi": { "input": 0.6, "output": 3, "read": 0.1 } }
```

A key prices every model id that starts with it, and overrides the built-in row.
Rates are USD per million tokens.

## What leaves your machine

The scripts open no network connection unless `config.json` has `"github": true`.
Then each report runs your own `gh` once to ask GitHub for pull requests that
involve you, updated since the report's first day; the request carries that date
and nothing else. The report they print goes to your agent, which
means it goes to your model provider like anything else in the conversation: folder
paths, commit subjects, the names of changed files, short excerpts of what you asked
your agents and what they answered and, when a repo has commits by someone else, their
email address.

So that the next report doesn't read the same logs again, the scripts keep what they
took from each Claude Code, Cowork, Codex and Grok log in `~/.claude/standup/cache.sqlite`,
which only you can open: your prompts and the agents' replies with secrets hidden, and
token counts. A log's copy goes when the log goes, and the whole file is thrown away
when Standup updates. Delete it whenever you like.

In Claude Code, the Claude app and Codex, the plugin also starts a small local MCP server,
`standup_mcp.py` (Codex finds it in `mcp.json`), and the skill gets its report from it wherever the agent has it. It
runs the same scripts on your computer, as you, and gives the agent the same report.
That is what makes Claude Cowork work, whose sandbox can't see your agents' session
files. So a Cowork session reads, through it, folders that Cowork itself does
not share with the sandbox. It passes on only the scripts' report flags and `--init`,
never one that writes or reads a file you name, and opens no network connection
either. Each report also carries your `style.md`, default voice and own voices, which
Cowork can't read. It writes only in `~/.claude/standup/`: `style.md`, a dated line under
`## Learned from feedback` when you correct an update, or removing that one line when you
say "forget that"; `config.json`, when you answer the setup questions; and an empty
`.lock` file, so two agents saving at once can't lose each other's change. Each file is
written whole or not at all. Tried in Cowork on December 4, 2026: the server ran on the Mac.

## The app

The same server makes Standup easy to find in apps with menus. It offers two
prompts: **Standup update**, which suggests the period, your units and the
voices as you fill it in, and **Set up Standup**. Claude Code lists them as
`/mcp__plugin_standup_standup__standup` and `…__setup`, next to `/standup:standup`.
Apps that show MCP Apps display the report as four cards: a poster of the
period, the update in six voices, an hour-by-hour map of agent work, your asks
and commits, and a receipt of tokens and cost. Pick a day, week, month or all of
it in the view's header (where the app doesn't let the view run the tool
itself, the card shows the prompt for your agent, with keys to send or copy it), and
save the card on top as a PNG with the key at the bottom right: the app saves it as a
file where it can, or it goes to the clipboard. The first report asks four questions on
a card of its own, before the report: where you post the update, who reads it, the voice,
and which of your projects are personal. The sliders key beside save asks them again.
**Write the update** asks your agent, and the text it
writes appears in the update card, in the voice you asked for. **Copy for Slack** copies it with the title and projects in bold the way that app reads them; the key beside it picks another app (Teams, Google Chat, Email, WhatsApp, Discord or plain text) and remembers it. Only an app that says
it shows MCP Apps gets the cards' data; the others get the report as text, and the
agent is never sent the report twice to fill the cards. The
view lives in `skills/standup/app/` and the server puts it together into one
file when an app asks for it: GSAP (its Standard licence) and the fonts
Allo and JetBrains Mono (SIL Open Font License, in `app/fonts/`)
are inlined, so the view makes no network requests.

Codex in the ChatGPT app shows the cards in the chat. Agents that can't show them (Codex,
Cursor, Gemini CLI, Grok, opencode and Claude Code, each in a terminal) open them in your browser instead, once the update is written:
`python3 skills/standup/standup_mcp.py --view day --unit work --updates -`, the update as
JSON on stdin. It serves the same view from your computer on `127.0.0.1`, under a
random path no other page can guess, and stops after 30 minutes with no tab open.
Everything works there that works in an app with tools: other periods, saving cards,
copying, setup and forgetting. Writing a new update is the one thing that needs your
agent, so that card gives you the prompt to copy.

An agent whose shell isn't on your computer (a claude.ai chat linked to the Claude app,
Cowork) asks the server instead: the `standup_view` tool opens the same cards in your
browser. The server doesn't tell the agent the cards are on screen, because an app can
say it shows them and not: the claude.ai chat does. It keeps the last 20 apps that
connected (name, version, capability names) in `~/.claude/standup/clients.jsonl`.
`python3 skills/standup/standup_mcp.py --export FILE day --unit work --updates -` writes
the cards as one static page instead; there, another period gives you the prompt to copy.

## Wrapped

Say "standup wrapped" (or "my wrapped", "print my year") and your year plays as
posters, one at a time, like stories: each poster up for six
seconds or longer when it has more to read, tap or click the right half (or the right
arrow, or swipe) for the next and the left half for the one before, and hold it down
(or press space) to pause. Each poster's parts come in as it was drawn: big words rise,
the grid's rules draw themselves, numbers count up, photographs push in slowly and the
small print comes last. With reduced motion on, posters cross-fade and nothing else moves.
The window is one ruled sheet, and the poster plays in its tallest cell, top to bottom.
Beside it are the name in letter cells, the keys, and a wall with a cell for each poster,
which fills in as they play; click a cell to go to its poster. The sheet takes the paper
and ink of the poster it shows. On a phone, and in a chat, the poster has the width and
the keys sit under it.
Pick marks the posters you'd post. After the last one the sheet turns to sharing: the wall
to pick from, the poster as it will be shared in the tall cell, a caption written from your two most striking numbers,
Share my Wrapped (the phone's share sheet with the posters and the caption; where that
can't take files, it saves them and copies the caption), Copy caption, X, LinkedIn, and
Download all PNGs, every poster as a 1080 x 1920 PNG.
With none picked it shares three: the first poster, one of what your agents said, and
the last.

It reads the same files as the week report for 1 January to today (`--since` and
`--until` for another window, `--unit` for another unit; with none, your `work`
unit, else every repo in your code folders). Where the agent has the Standup MCP
server, it calls `standup_wrapped`: apps that show MCP Apps play the posters in the
chat, from `ui://standup/wrapped.html`.
That page carries the template, the fonts and GSAP, about 1 MB; its pictures, about
5 MB, it asks the server for in batches of under 700 KB through
`standup_wrapped_pictures`, a tool only the view can call, so no message is large and
no picture reaches the model. An app with no views gets the posters as one HTML file on
your computer, opened in your browser; so does `open`, which the agent sets when the chat
can't show them (a claude.ai chat linked to the Claude app). Agents in a terminal open the same player in your browser
with `python3 skills/standup/standup_mcp.py --view wrapped`, and
`python3 skills/standup/standup_wrapped.py` still writes everything into one HTML page in
`~/.claude/standup/wrapped/` (the temp folder when that can't be written) and opens it.

After the numbers comes the work: what the year was about, the kinds of work, who it
was for, who you worked with (the labs, their models, and each agent month by month),
the project you worked on most, a poster for each month and a timeline of it
all. The Months key goes straight there, and after the last poster a key copies the same year as
text for a yearly review. These are in every Wrapped. With one project all year, or in
a month of little else, they show its parts instead: what was done on sign-in, on
invoices, on the app. With dozens, they show the ones you gave the most days.

Those posters show projects, not folders. Your agent names them once, with
`standup_year`: it reads what each folder says about itself (its README, who owns its
git remote, what was done in it), gives it a name, a company, an initiative and a kind
of work, and writes a few plain lines for each month. It keeps them in
`~/.claude/standup/projects.json`; tell your agent what to change, or edit the file.
A folder with no name yet shows its README's title, or its own name without the
technical parts. "What did I work on this year?" (or "in 2026", or "a wrapped of my
year") prints Wrapped with a few lines under it; ask for a yearly review for the text
alone, or run
`python3 skills/standup/standup_year.py`.

Each run deals up to 17 posters of numbers from a deck of 61, then the work, 36 in all from a full year; posters whose numbers are too
small to fill them are left out, and a window with no prompts prints none.
Shuffle deals another set, and each poster saves as a 1080 x 1920 PNG or a PDF to
print. The page holds everything it shows: the template, the pictures and the
fonts in `skills/standup/wrapped/` (fonts under the SIL Open Font License, in
`wrapped/fonts/licences/`), and GSAP 3.12.5 from `app/gsap.min.js` (free under its
Standard licence, https://gsap.com/standard-license; the notice is at the top of the
file). It opens no network connection and calls no model; the
pictures were made once, ahead of time. The agents' and labs' marks are from LobeHub
Icons (MIT); each is its owner's trademark, used only to name it. The posters show your project names, a
conversation's title and prompts you typed more than once. Project names, Hidden by
default, saves and shares them as Project 1, Company 1 and no titles or topics; prompts still show, so
read a poster before you share it.

To show your projects but not one of them, say "redact Acme in my Wrapped". A black band
covers those words on every poster, inside sentences and prompts too, and the page itself
no longer holds them. It is kept under `hidden` in `projects.json`, for next time. Only the
words you give are covered, so for a client name its projects too.

## License

MIT. See [`LICENSE`](LICENSE).
