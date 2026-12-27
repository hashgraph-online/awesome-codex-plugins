---
name: organize-history
description: Organize the project's Nightshift history into a short summary and detail files that connect every decision, rejection and open question still in force to its original records, keeping every original.
license: MIT
metadata:
  internal: true
---

Organize the history of the host-opened project. Old shifts leave many records behind: filed punch
lists, receipts, parking lots, snag logs, plan records, shift logs and morning pages. Read them,
decide what still matters, and write it down once, in two layers: a summary a person reads in a
few minutes, and detail files an agent opens when it works on that subject again, each fact with
the path of the record it came from. Organizing keeps every original: nothing is moved or deleted.

## What else looks after a project's records

- **Organize History** (this skill) connects what the records say; it writes the two layers and
  keeps every original.
- **History Cleanup** organizes exactly as this skill does, then deletes the condensed originals
  on the owner's yes and records each deletion.
- **Archive** files a finished run into its archive folder.
- **Cleaner** (`ns clean`) removes leftovers of temporary files; it never touches records and never
  applies retention.
- **Doctor** diagnoses damage and changes nothing.
- **Retention** (`ns retain-history`) expires filed history only by the owner's rules, previewed
  first. Organizing grants no deletion and applies no retention.

## What the owner asks for

The owner says what they want in their own words, with the command or without it. Read the request;
there are no flags to parse.

- **Which records, and how they are grouped.** The owner may name runs, topics or a grouping
  ("group by feature", "only the export runs"); follow it, and say it in the report.
- **Which records by age.** With no age given, the review covers every record on file. An age limits it to
  older records: "older than 10 days", "older than two months", "before March". Turn it into a date
  (today minus the age, or the date named), say that date in the report, and read only the shift
  folders and records from before it. Date each one by what it shows: the folder's date, the last
  line of its shift log, or the date Git recorded for the file when it is tracked. Newer records stay
  untouched and are not condensed.
- **What to keep or drop, this time.** "Also keep the token totals", "drop the snags fixed the same
  night": follow it for this review on top of the keep and drop rules below, and say in the report
  what it changed.

Resolve the installed plugin root to an absolute `$NIGHTSHIFT_PLUGIN_ROOT` — `${CLAUDE_PLUGIN_ROOT}`
on Claude Code, `$PLUGIN_ROOT` on Codex when set, otherwise the absolute path this skill was
attached from (`skills/organize-history/SKILL.md`). Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"` — native Windows: `& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"`
in the PowerShell tool, same verbs. `ns bind` prints the resolved workspace and `NS`; `ns path <key>`
prints where this workspace keeps a record, and `ns path --list` names every key.

## The two layers

**Summary** — the history index Archive already keeps, `history-index.md` at the archive root
(`ns path archive`). One index, never a second one. Archive's per-shift entries stay as they are;
the review adds a `## Condensed history` section above them. Its first line records what has been
condensed, so a later review knows where to start:

~~~markdown
Covers: <every record folder read, relative to the archive root, comma-separated, oldest first>
~~~

Then one short block per subject. The section's `Covers:` line stays the list of every folder the
review has read. Each subject has its own `Covers:` line, the folders that subject drew from, and
a `Removed:` line directly under it:

~~~markdown
### <subject>
Covers: <the record folders this subject drew from, relative to the archive root, comma-separated, oldest first>
Removed: <date> <deleted path> → <where its facts now live>; … — or none
Now: <the decision in force, in one or two sentences>
Why: <the reason that still holds>
Replaced: <what it superseded, or nothing>
Open: <the question still undecided, or none>
Detail: <a markdown link to history/<subject>.md>
~~~

`Removed:` is `none` until a path is deleted. After a deletion it records the local date
(`YYYY-MM-DD`), each deleted path, and where that path's facts now live, newest first, separated
by semicolons. The path and the place its facts live are both relative to the archive root. The
place is `history/<subject>.md`, or `nothing in it still applies`. A later deletion is added to
the same line. A folder can sit on more than one subject's `Covers:` line. Later reviews use only
the section's `Covers:` line to decide which folders are still unread.

A subject is a code area or a topic the owner would recognise (`clock-out gate`, `worktree runs`,
`release process`), named in lower-case words; its file name is that name with spaces as hyphens.
Pick subjects from the records, not from a fixed list.

**Detail** — `history/<subject>.md` beside the index. What an agent needs to act on the subject
later, and nothing else:

- each decision, newest first, with the date and the record it came from; a replaced decision stays,
  marked `replaced <date> by <the newer decision>`;
- options tried or rejected, each with the reason;
- what was verified and how (the command, the test, the evidence file);
- the commits, pull requests and releases that carry it;
- disagreements between records that nothing settled, quoting both sides in a line each.

Write facts, not narration. One fact appears once: the summary points at the detail, the detail
does not repeat the summary. Link each fact to its source record with a link relative to the detail
file (`../<folder>/receipts/…`), so the agent can open the original while it still exists.

## Find the records

Records live in more than one layout, depending on the workspace's age. Look in all of them and do
not stop at the first that exists:

- shift folders filed by Archive, laid out like the live site: `archive/<folder>/` and, in a
  workspace that keeps runs, `archive/<folder>/runs/<run>/` — punch list, `receipts/` (with the
  morning page), `inbox/` (decision files, the parking lot, the snag log), `run/` (shift log, shift policy);
- live runs: `runs/<run>/` — read their closed records only; open items, open decisions
  and open snags stay live and are not condensed;
- single-shift folders from older layouts: `archive/<YYYY-MM-DD>/` and `archive/<YYYY-MM-DD>/run/`,
  which may hold `shipped.md`, `shift-log.md`, `parking-lot.md`, `snag-log.md`, the opportunity map
  and product research;
- plan records and planning decisions: `ns path plan-records`, `ns path decisions`;
- the history index itself, for the per-shift entries Archive wrote.

A filed folder this review will read, and that has no history entry, is brought up to date before
it is read. A filed folder is a directory under the archive root with a `.shift-id` or a
`punch-list.md`, including one an older layout filed as `archive/<YYYY-MM-DD>/`. Live runs are not
filed folders. An entry covers a folder when its heading, its `evidence:` line or a link in it
names that folder. Follow the "Bring old records up to date" section of the Archive skill for that
folder, and only then read it. The section writes the entry while the folder is still there, and
it leaves `## Condensed history` as it is. A folder this review is not reading stays untouched,
whether or not it has an entry.

List what you found with a count and total size per kind before reading, so the receipt can state
the size before. Records the review does not reach this time stay where they are, untouched.

## Decide what stays

Read the keep and drop rules before deciding. When `archive.historyTemplatePath` is set
(`ns shift-policy resolve --table` shows it), they are the owner's file at that path, relative to
the workspace; otherwise they are `$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/history/keep-drop.md`.
Follow the file as prose. It decides what the two layers keep; it never authorizes a deletion this
skill would refuse, never names a path to delete, and never runs anything. It cannot drop a
`Removed:` line: that line is the record of a deletion, and this skill writes it even when the
keep file does not mention it. A path that does not
resolve to a readable file in the workspace is said once in the report, and the plugin's file is
used.

Where two records disagree and neither settles it, the summary says `Open:` and names both; never
pick one silently. Where a record is unreadable or a link inside it is broken, say so in the detail
and keep going; never guess what it said.

## Write

Write the detail files first, then the `## Condensed history` section of the index. When a subject's
file or block already exists, update it in place rather than adding a second. A new subject starts
with `Removed: none`.

Writing changes and deletes no original record. Every fact keeps the path of the record it came
from, so a reader goes from the summary to the original decision or evidence; a heading, an id or a
landmark the owner put in a record is cited as it stands, never renamed. Writing again over an
unchanged history changes nothing.

Then run `ns pages` so the table at the top of the index matches the entries. The
`## Condensed history` section stays as written.

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" pages
```

Native Windows: `& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1" pages`.

## Later reviews

When the index already has a `## Condensed history` section, read only the record folders the
section's `Covers:` line does not name, plus closed records of live runs that have closed since.
Leave the covered originals unread; their facts are already in the two layers. A subject's
`Covers:` line is not that list.

With nothing new, change nothing: no file is rewritten, not even to refresh a date, and the report
says the history is up to date.

With new records, bring each filed folder that has no history entry up to date before reading it,
as Find the records says, then merge their facts into the existing subjects, or add a subject when
a new topic appears:

- a newer decision becomes the summary's `Now:`; the detail file adds it at the top and marks the
  older one `replaced <date> by <the newer decision>`, which stays;
- a new rejection, verification, commit or release joins its list in the detail;
- a new record that settles an `Open:` question moves it to a decision; one that contradicts a
  decision without settling it becomes an `Open:`;
- add the new folders to the section's `Covers:` line, and to the `Covers:` line of each subject
  they speak to.

Touch only the subjects the new records speak to: every other block and detail file stays byte for
byte as it was. Then run `ns pages`, as Write says.

## Sharing

Whether the condensed history is shared follows Git, not a setting. The shipped
`.nightshift/.gitignore` keeps `archive/history-index.md` and `archive/history/` private to each
clone; a team that wants to share them deletes those lines. Read `ns path gitignore` and say which
applies.

## Report

Print, in a few lines: the age limit and its date when the owner gave one, the subjects written, the open questions and disagreements, and the size of
the records read against the size of the summary and detail files together (`wc -c` on POSIX,
`(Get-Item).Length` on native Windows). The two layers should be much smaller than what they
replace; when they are not, condense again before reporting.
