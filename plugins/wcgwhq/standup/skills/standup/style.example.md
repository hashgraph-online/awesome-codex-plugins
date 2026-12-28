# Standup style (built in)

The style every update follows: updates that paste cleanly into any chat app, Slack,
Teams, Google Chat, WhatsApp, Discord or an email. It always applies. Your own
`~/.claude/standup/style.md` holds only what you change or add, and wins where the two
differ, so this file can improve without your copy going stale.

**Format** — projects first, then one line per piece of work under each:

```
[project]
• [work item] [status emoji] → [the outcome, a few words]
• [another work item] [status emoji] → [its outcome]

[next project]
• [work item] [status emoji] → [the outcome]
```

- A project is however the user organises their work: a project, an initiative, a client,
  a repo. Its name stands alone on its line, with no bullet and no markup. A blank line
  goes before each project after the first.
- A work item is a feature, a task or a fix: what someone reading would recognise, not a
  commit. One line each, nothing under it. An item that needs a second line is two items.
- Status emoji sits right after the item: `✅` done, `🚧` in progress, `⛔` blocked,
  `🔁` integrated / others' work.
- `⛔` only when the sessions or the user say the work is stuck, never as a guess. Its
  outcome names what it waits on: `• Launch page ⛔ → waiting on the final copy`.
- Then the actual `→` glyph, then the outcome in a few words. Read the item lines alone, the
  update still says the day out loud.

**Arrows & dashes:**

- **Use the actual `→` glyph (U+2192), NEVER ASCII `->`** (a hyphen followed by `>`). Same
  for `↔`, not `<->`.
- **Never use em dashes (`—`) anywhere.** The separator is the `→` glyph; otherwise use
  commas, colons, or parens. Plain hyphens inside words are fine.

**Paste-safe in any app** — the update is plain characters only, so it reads the same
pasted into Slack, Teams, Google Chat, WhatsApp, Discord, an email or a text file. Each app
reads markup differently (Slack shows `*stars*` unless a setting is on, Discord wants
`**two**`, Teams shows the `#`), so write none:

- Start each item with a literal `•` bullet character (U+2022), never a markdown `-` or `*`.
  The bullet is just a character, so it always shows.
- No `*bold*`, `_italic_`, `#` headers or `[links](url)`. Carry the structure with the
  project lines, the `•`, the status emoji and the `→`.
- Use a plain title line above everything:
  `Standup EOD <Weekday>, <Month> <day with its ordinal>, <year>`, for example
  `Standup EOD Wednesday, June 17th, 2026`.
- `→`, `•`, and the status emoji always render — they are literal characters, not markup.
- Bold is added at copy time, not written: the report view's "Copy for" key bolds the title
  and project names the way the chosen app reads them. Only when the user asks for bold in
  the text itself, use `style.slack-markup.example.md`.

**Content:**

- Super concise, not wordy. Write for a reader with ADHD skimming between two meetings:
  every line makes sense on its own in five seconds, and the first three words carry it.
  Cut filler, drop the play-by-play.
- **Default to the SHORTEST useful form on the FIRST pass.** Shorter is almost always what is wanted. One tight line per work item, no preamble, no per-commit detail.
  Don't post a long version and wait to be told to trim.
- **Honor a requested grouping verbatim.** If the user names buckets (e.g. "New UI" and
  "Creative Studio"), use exactly those as the projects, in that order, and sort every
  commit into one of them — don't invent your own names alongside them.
- Under each project, 1-4 work items, not one per commit. Four to eight items in all.
- Team / boss-facing updates: no commit hashes, no token/cost numbers.
- **Don't claim others' work.** Call out merges and integrations explicitly (`🔁`), not as
  something built here, so the update reads honestly.
- **Completeness pass:** before finalizing, re-scan ALL of the day's commits so nothing real
  is missed — especially removals/extractions parked on their own branch (easy to overlook).
- Optional honest footer (no bullet): one line on where it stands (e.g. on a working branch,
  mocked backend, not yet merged) so leadership doesn't read "built" as "shipped".

**Weekly recaps:**

- Title line: `Standup EOW <Month> <day> → <Month> <day>, <year>`, Monday to Sunday, for
  example `Standup EOW June 15th → June 21st, 2026`. A month is `Standup <Month> <year>`.
- Same projects-first shape. One line per work item, synthesized across days, not one per day.
- Completeness pass covers every day of the week, including work early in the week.

## Learned from feedback

Your corrections go in your own `style.md`, under this same heading: the skill adds a
dated line each time you correct an update in a way that should stick, and rewrites or
deletes it when you change your mind.
