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
- **History Cleanup** offers the raw data of filed shifts first, which is nearly all of their size.
  When the owner asks for the records too, it organizes exactly as this skill does, then deletes the
  condensed originals on the owner's yes and records each deletion.
- **Archive** files a finished shift into its archive folder.
- **Cleaner** (`ns clean`) removes leftovers of temporary files; it never touches records and never
  applies retention.
- **Doctor** diagnoses damage and changes nothing.
- **Retention** (`ns retain-history`) expires filed history only by the owner's rules, previewed
  first. Organizing grants no deletion and applies no retention.

## What the owner asks for

The owner says what they want in their own words, with the command or without it. Read the request;
there are no flags to parse.

- **Which records, and how they are grouped.** The owner may name shifts, topics or a grouping
  ("group by feature", "only the export shifts"); follow it, and say it in the report.
- **Which records by age.** With no age given, the review covers every record on file. An age limits it to
  older records: "older than 10 days", "older than two months", "before March". Turn it into a date
  (today minus the age, or the date named), say that date in the report, and read only the shift
  folders and records from before it. Date each one by what it shows: the folder's date, the last
  line of its shift log, or the date Git recorded for the file when it is tracked. Newer records stay
  untouched and are not condensed.
- **What to keep or drop, this time.** "Also keep the token totals", "drop the snags fixed the same
  night": follow it for this review on top of the rules below, and say in the report what it changed.
- **What to keep or drop from now on.** "Always keep the prices" is an extra rule: save it before
  deciding, as "Decide what stays" says.

Resolve `$NIGHTSHIFT_PLUGIN_ROOT` to the copy this host installed, as an absolute path:
`${CLAUDE_PLUGIN_ROOT}` on Claude Code, `${CURSOR_PLUGIN_ROOT}` on Cursor, `$PLUGIN_ROOT` on Codex when
set, otherwise the plugin folder this skill was loaded from, which holds `skills/organize-history/SKILL.md`. A copy
another host installed is the wrong runtime. Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; on native Windows that is
`& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"` in the PowerShell tool, with the same verbs. It finds the
host and the workspace. `ns help` lists the verbs, `ns <verb> --help` explains one, and `ns bind` prints
the workspace and `$NS`, its `.nightshift/` folder. `$SHIFT` below is the folder of the shift in hand,
`$NS/shifts/<name>/`. Set `NIGHTSHIFT_SHIFT=<name>` on a command to say which shift it means (native
Windows: `$env:NIGHTSHIFT_SHIFT`), and `ns path <key>` prints where a file is (`ns path --list` names
every key). The working directory persists between calls, so never use a bare relative path.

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

A subject is a code area or a topic the owner would recognise (`clock-out gate`, `worktrees`,
`release process`), named in lower-case words; its file name is that name with spaces as hyphens.
Pick subjects from the records, not from a fixed list.

**Detail** — `history/<subject>.md` beside the index. What an agent needs to act on the subject
later, and nothing else:

- each decision, newest first, with the date and the record it came from; a replaced decision stays,
  marked `replaced <date> by <the newer decision>`;
- each rejected option, with what was tried, the measured result, how it was measured and why it
  stopped, the reason marked open (weak or out of date), conditional (true only while something named
  holds) or closed (clear and proven). Only a closed reason stops a new try. Where the record holds no
  measurement, say so;
- what was verified and how (the command, the test, the evidence file);
- the commits, pull requests and releases that carry it;
- disagreements between records that nothing settled, quoting both sides in a line each.

Write facts, not narration. One fact appears once: the summary points at the detail, the detail
does not repeat the summary. Link each fact to its source record with a link relative to the detail
file (`../<folder>/receipts/…`), so the agent can open the original while it still exists.

## A delivery summary for each shift

Beside the subjects, write one file for each filed shift this review covers, `history/shifts/<folder>.md`
at the archive root, named as the shift's archive folder. The app shows it in History, so it must read
on its own once the shift's records are gone. It has every completed item, also one later work replaced:

~~~markdown
# <the shift's title>

Items: <how many items the shift completed>
Usage: <time and tokens, as its records give them>
Missing: <n. title of a completed item you could not cover>; … — leave the line out when there is none

## <n>. <the item's title> <!-- id: <its id> -->
Outcome: <what shipped>
Verification: <what was checked, and the result>
Limitations: <what it does not do>
Decisions: <each decision about it, with the answer and the reason written out>
References: <commits and pull requests>
~~~

Leave out a field the records say nothing about. Never read a tick as proof: an item with no recorded
outcome or check keeps that field out, and the app shows it as not covered. Links are relative to the file.

## Find the records

Records live in more than one layout, depending on the workspace's age. Look in all of them and do
not stop at the first that exists:

- shift folders filed by Archive: `archive/<folder>/` — punch list, `receipts/` (with the
  morning page), `inbox/` (decision files, the parking lot, snag files, the snag log), the plan's `plan-record.md`,
  `discussion.md` and `decisions/`, `agents/` and `runtime/` (shift log, shift policy);
- live shifts: `shifts/<name>/` — read their closed records only; open items, open decisions
  and open snags stay live and are not condensed;
- folders an older layout filed: `archive/<YYYY-MM-DD>/`, some with `runs/<name>/` or `run/` inside,
  which may hold `shipped.md`, `shift-log.md`, `parking-lot.md`, `snag-log.md`, the opportunity map
  and product research;
- plan records and planning decisions: `ns path plan-records`, `ns path decisions`;
- the history index itself, for the per-shift entries Archive wrote.

A filed folder this review will read, and that has no history entry, is brought up to date before
it is read. A filed folder is a directory under the archive root with a `.shift-id`, a `contract.md` or
a `punch-list.md`, including one an older layout filed as `archive/<YYYY-MM-DD>/`. Live shifts are not
filed folders. An entry covers a folder when its heading, its `evidence:` line or a link in it
names that folder. Follow the "Bring old records up to date" section of the Archive skill for that
folder, and only then read it. The section writes the entry while the folder is still there, and
it leaves `## Condensed history` as it is. A folder this review is not reading stays untouched,
whether or not it has an entry.

List what you found with a count and total size per kind before reading, so the receipt can state
the size before. Records the review does not reach this time stay where they are, untouched.

## Decide what stays

Read the rules this review follows before deciding:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" history-rules
```

Inside a shift, add `--shift <name>`: a shift can name a copy of its own. Read no other file for the
rules. It prints, in this order:

- the `Rules used:` line, which names them: the built-in ones or the project's own copy, and the
  project's extra rules when it has any. The report copies this line as it stands;
- the file the rules come from. When it says that the built-in rules have changed since the copy was
  made, say that in one line of the report, follow the copy, and leave it as it is;
- the rules in full;
- the project's extra rules, under `# Extra rules`. Follow them on top of the rules above; where the
  two disagree, the extra rule wins.

Follow all of them as prose. They decide what the two layers keep; none of them, an extra rule
included, authorizes a deletion this skill would refuse, names a path to delete, or runs anything.
None can drop a `Removed:` line: that line is the record of a deletion, and this skill writes it even
when the rules do not mention it. When the command fails, write nothing and tell the owner what it
says: a rule that could not be read may be the one that keeps something.

The owner adds a rule for every review from now on in their own words. Write it below the ones that
`extra.text` holds in the output of `ns history-rules --json`, in a file of its own, show them the
result, and save it with `ns history-rules save-extra --from <file>`. The built-in rules or the copy
stay as they are. Change or take out one extra rule the same way; `ns history-rules remove-extra`
takes them all away.

Where two records disagree and neither settles it, the summary says `Open:` and names both; never
pick one silently. Where a record is unreadable or a link inside it is broken, say so in the detail
and keep going; never guess what it said.

## Write

Write the detail files and the delivery summaries first, then the `## Condensed history` section of
the index. When a subject's file or block already exists, update it in place rather than adding a
second. A new subject starts with `Removed: none`.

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
section's `Covers:` line does not name, plus closed records of live shifts that have closed since.
Leave the covered originals unread; their facts are already in the two layers. A subject's
`Covers:` line is not that list. A rule added or changed since holds for the records this review
reads. When the owner wants it applied to covered folders too, read again those that still exist, for
that rule alone.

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

Print, in a few lines: the `Rules used:` line as `ns history-rules` printed it, and what the owner
asked to keep or drop this time; the age limit and its date when the owner gave one; the subjects
written; the open questions and disagreements; and the size of the records read against the size of
the summary and detail files together (`wc -c` on POSIX, `(Get-Item).Length` on native Windows). The
two layers should be much smaller than what they replace; when they are not, condense again before
reporting.
