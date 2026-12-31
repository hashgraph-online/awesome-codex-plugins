# bay-area-ai-events

The Bay Area has hundreds of AI events a quarter, spread across a Google Sheet, 20+ Luma calendars and community sites.
This tool pulls them all into one calendar.

One command pulls every source, removes duplicates and writes a single `.ics` file. You import that file into
Google Calendar, Outlook or Apple Calendar. It also ships as an agent skill, so Claude Code, Codex, Cursor or Gemini CLI can find events,
rank them against your goals and hand you the calendar file.

- Python 3.9+, standard library only, no API keys, no logins.
- A dead source does not stop the run. It is reported by name with the reason.
- Re-runs add only new events (`--exclude` your earlier imports).

## Quickstart

```sh
git clone https://github.com/tonydzi/bay-area-ai-events
cd bay-area-ai-events
python run.py --from 2027-01-01 --to 2027-03-31 --out events.ics
```

Then in Google Calendar: create a new calendar (Settings → Add calendar → Create new calendar), and
Settings → Import & export → Import → `events.ics` → choose that new calendar. A separate calendar lets you
hide or remove the whole batch in one click.

Options:

| Flag | Meaning |
|---|---|
| `--from`, `--to` | Date window, inclusive (default: today to today+90) |
| `--out events.ics` | Calendar file to write |
| `--exclude old.ics ...` | ICS files you already imported; their events are skipped (series-aware) |
| `--reminders 14,7` | Reminder days before each event (default 14 and 7); `0` = at the start; `none` or empty = no alarms |
| `--region bay` | `bay` (whole Bay Area, default) or `sf` (San Francisco city); defined in `sources.json` |
| `--json rows.json` | Also dump the deduplicated rows for ranking or your own scripts |
| `--only sheet,luma,web` | Run only some source groups |
| `--sources my.json` | Use another source registry (sheet id, tabs, Luma calendars, web feeds, regions) |

At the end you get a per-source table:

```
Source                          Group  Status       In window   Total  Note
Cerebral Valley sheet (event)   sheet  checked              N       N
Mox (luma.com/mox)              luma   empty                0       N
devpost.com (in-person ...)     web    unavailable          0       0  HTTPError: ...
sources: checked N / empty N / unavailable N
```

Exit code is 0 if at least one source was read and 2 if every source was unavailable (then the `--out` file is
left unchanged, so an outage never wipes your last good calendar). A reversed range (`--from` later than `--to`) also exits 2
with an error, before any source is fetched and without touching `--out`. A Luma feed that answers HTTP 200 with something
other than an iCalendar (an HTML error or bot-check page) counts as `unavailable`, not `empty`. Other bad input (unknown region, missing `--exclude` file) exits 1.

## Sources

All sources live in [`sources.json`](sources.json). Every puller reads that file. To add a Luma calendar, add one line.

| Group | Source | How it is read |
|---|---|---|
| sheet | Cerebral Valley public Google Sheet (`1P6ut7vL-gXKbeDeh3nuPqBjoCupjIt87Sw7TnhumBSU`), events and hackathons tabs | CSV export, no login |
| luma | 22 community calendars: Bond AI, AI Tinkerers, Frontier Tower, Latent Space, South Park Commons, Mox, The AI Collective, AGI House, SF Hackathon Collection, AI Council, Homebrew and more | Public Luma ICS feeds, no login |
| web | api.cerebralvalley.ai, sanfranciscoaievents.com (JSON Feed), foundercal.com, Devpost in-person hackathons | Public JSON endpoints, no key |
| manual | Community spaces: Vivarium, AGI House, Mox, Frontier Tower, The Kernel, South Park Commons, Shack15, Latent Space, AI Tinkerers, The AI Collective; plus cerebralvalley.ai/events, Luma discover, Partiful, Meetup, Eventbrite, vendor event pages | Listed with URLs for a human or an agent to open; not scraped |

Three of the web endpoints are undocumented. If one suddenly shows `unavailable` or 0 rows, its parser probably needs a fix.
Bot-protected pages are never bypassed. Limits: events whose `DTSTART` is not a valid RFC 5545 value are skipped (the rest of
that feed is kept).

## How dedup works

- **One-off events:** the same URL is a duplicate at any date (organizers move dates; `lu.ma` = `luma.com`).
- **Series:** when several rows share one URL (a weekly meetup page), each date is kept. A row is a duplicate only if
  the same URL is already within ±1 day.
- **Near-duplicate titles:** the same title without the year and trailing labels, within ±1 day, because feeds convert UTC to
  the California date differently. On an adjacent day the equal title counts only when the links are equal or one side has
  no link: the same title with two different links on two evenings stays two events.
- **Two sessions on one day:** an equal title on the same day is a duplicate, unless both events have an exact start time,
  the times are 2 hours or more apart and both have links that differ (a 10:00 and an 18:00 session with their own pages).
  The same event listed by two sources has two links but one time, so it still merges.
- **Unknown end time:** when a feed gives a start but no end, the event is written with `DTSTART` only (no `DTEND`).
- **Earlier imports:** the same checks run against every `--exclude` file.
- **Near-duplicate titles, prefix form:** "Demo Day" vs "Demo Day Finals" count as one event only on the same day.
- **Series seen before:** a URL that an `--exclude` file holds on 2+ dates stays a series, so the last new date is kept.
- **Stable UIDs:** the UID is a hash of the normalized URL and the start date (title and date without a URL). It never
  depends on the rest of the export, so re-importing updates events and does not duplicate them. Tradeoff: if a
  one-off event moves to a new date it gets a new UID, and the old copy stays in your calendar until you delete it.
- **Time zones:** Luma times given with `TZID=` are converted from that zone (not read as UTC). Sheet times are written
  as `TZID=America/Los_Angeles` and the file carries the matching `VTIMEZONE` block.

## Why this exists (numbers from one real run)

- On 2026-12-21 the Cerebral Valley sheet had **180** future in-person Bay Area rows, and **145** of them were
  missing from a Luma-only search.
- Merging 4 feeds gave **462** unique events after removing **11** duplicates.
- A dedup bug that collapsed weekly series (every Thursday at one URL) into a single event was caught by tests.
  The series tests now guard against it.

## Install as an agent plugin or skill

The skill lives in [`skills/bay-area-ai-events/SKILL.md`](skills/bay-area-ai-events/SKILL.md) in the open Agent Skills
format (YAML frontmatter `name` + `description`). It covers when to use the skill, the steps, a ranking rubric (goal fit, who
attends, cost, distance, deadline), the checks to run before saying done, and the known failure modes.
The skill calls `run.py`, so the agent needs the repository (a plugin install brings it along).

- **Any agent, one command** ([skills CLI](https://github.com/vercel-labs/skills)):
  `npx skills add tonydzi/bay-area-ai-events`
- **Claude Code plugin** (manifest `.claude-plugin/plugin.json`, marketplace `.claude-plugin/marketplace.json`):
  `/plugin install bay-area-ai-events --marketplace tonydzi/bay-area-ai-events`
  (older Claude Code: `/plugin marketplace add tonydzi/bay-area-ai-events`, then `/plugin install bay-area-ai-events@bay-area-ai-events`).
- **Codex plugin** (manifest `.codex-plugin/plugin.json`, icon `assets/icon.png`): add this repository as a plugin
  source in Codex and install `bay-area-ai-events`, or copy `skills/bay-area-ai-events` into `~/.agents/skills/`.
- **Gemini CLI extension** (manifest `gemini-extension.json`):
  `gemini extensions install https://github.com/tonydzi/bay-area-ai-events`
- **Manual:** copy `skills/bay-area-ai-events` to `~/.claude/skills/` (Claude Code) or to the skills folder your agent reads,
  or point the agent at `SKILL.md` ("follow skills/bay-area-ai-events/SKILL.md").

## Other scripts

- `scripts/cv_sheet_pull.py`, `scripts/luma_feeds_pull.py`, `scripts/web_feeds_pull.py` run one source group each and write JSON.
- `scripts/events_to_ics.py` turns JSON rows into an ICS file (`--in a.json b.json --exclude old.ics --out new.ics`).
- `scripts/merge_ics.py` merges several ICS files you already imported into one deduplicated calendar
  (one `VTIMEZONE` per zone, long lines re-folded). It uses the same title rule as above: an equal title on an adjacent day
  merges only when the links are equal or one side has no link.
- `tools/make_icon.py` redraws `assets/icon.png` with the standard library only.

## Security

See [SECURITY.md](SECURITY.md): report through a private GitHub security advisory. The tool reads only public feeds,
writes only the local files you name and uses no credentials.

## Tests

```sh
python -m pytest -q
```

The tests run without network: HTTP is faked with local fixtures, and any real `urlopen` call fails the test.

## License

MIT, see [LICENSE.md](LICENSE.md). Copyright 2026 Anton Dziatkovskii ([github.com/tonydzi](https://github.com/tonydzi)),
Palo Alto AI Research Lab.
