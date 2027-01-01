# Bring old records up to date

What to fill in after records moved. The index and its entry shape are in
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/history/history-index.md`, called the history index page below.

`ns migrate-state --apply` moves the files. It rewrites links that would
break, and it rewrites old paths written as plain text in the punch list, the parking lot and the
snag log. Its last line says that the migration is complete, or what is left and to follow the Archive skill's
section of this name; it names each filed folder with no history entry above that line. Do it once, then.
A preview changes nothing, so there is nothing to fill in.

It also gives each decision that a filed shift's parking lot holds as an entry a decision file of its
own, on a workspace already at the current layout too. The file has the day, the shift, the answer and
the name that the entry and the shift's records give, and the parking lot becomes the page that links to
the files. Do not make those files by hand, and ask the owner nothing about one that is still open: it is
listed as open, and the owner answers it when they want to.

It gives each entry of a snag log a snag file of its own the same way: live shifts, the project's log,
and archived shifts. The log becomes the page that links to the files. Text that is no snag stays in the
log and is named. Do not make those files by hand.

History cleanup runs these steps first for a filed folder that has no history entry. The same
steps, for that folder.

The script does not write history, and it does not guess a name or a figure.
`ns archive-receipts --index-missing` writes each missing entry from the filed folder's records.
A figure nobody recorded reads `unavailable`. Never invent a count, a time or a total. After the
entries are there, fill in only what the records do not hold, such as a pull request or a
release, and the names below.

## Settle what the migration left

`ns migrate-state`, `ns repair archive` and Doctor name each record they could not place, and point to
this page. You place it: the records nearly always say where it belongs. Do this before the history
entries below, while no shift is at work.

Nothing is deleted, and two records that differ are never merged into one. Read before you move: the punch
list's title and items, the item ids that end receipt names, the shift that an identity file, saved settings or
a log names, dates, and links in both directions. A name or a date alone proves nothing. Ask the owner only
about a record whose text and links do not say where it belongs, once for all of them, with what you read.
When the owner is away, leave those where they are.

One command moves what you have placed. Every link that names what moves follows it, a private record stays
out of Git, and it refuses a place that is taken:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" migrate-state --move <record> --to <place>           # look only
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" migrate-state --move <record> --to <place> --apply   # make the move
```

Native Windows: `& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"` with the same arguments. Both paths start
in the records folder, a record can be a file or a folder, and `--move … --to …` repeats for several moves
at once. Do not move a record any other way: its links would break.

**A list that stays in one file.** The migration writes each `punch-list.md` as a contract and a file for each
item. One that somebody wrote in another shape stays, and its line says why: items under headings of their own,
a box that does not read as an item's, no `## Items` heading, or files beside it that do not hold all of it. You
read it, write it in the shape below without losing a word, and the next apply does the rest.

The first line of `ns migrate-state` says which layout the project has. This is the current one, the same for a
plan, a live shift and a filed one:

- `contract.md`: everything above the items: the title, the rules, the settings, the gates and the plan, and
  what was written after the items, such as `## Notes`.
- `items/<NN>-<title>-<id>.md`: one item: its title, its one box with its id, then its own lines.
- `README.md`: the home page, which `ns pages` builds. Never write it by hand.

Mend each list that a line names, one at a time:

1. Read all of it, and the receipts beside it. Copy the file outside the records folder, to compare with at the end.
2. In `punch-list.md`, put every item under one `## Items` heading, in the order they stand, each opened by a line of
   its own at the start of the line: `- [ ] **<title>**`, `- [x]` when done, `- [-]` when stopped at its budget. Keep
   an id's comment at the end of that line. What says more of an item stands under it, two spaces in, a
   box for one of its steps included.
   - Items under headings of their own: write the heading's words under each item it covers, as
     `- Group: <the heading's words>`, and take the heading out.
   - No `## Items` heading: put it above the first item.
   - Another sign before the box, `* [ ]` or `1. [ ]`: write `- [ ]`, or set the line two spaces in when it is a step of
     the item above.
   - Another mark in the box, `- [~]` or `- [?]`: what a receipt, the shift log or the item's own words say decides
     it. When they do not, write `- [ ]`, with `- State: unknown, the list said [~]` under it.
   - Words between two items: under the item they speak of. Words about the whole list go above `## Items`.
3. Run `ns migrate-state --apply` again. It writes the files, mends the links to the old list, and takes the
   list away once they hold every line of it.
4. Compare your copy with the contract and the items: every line is there. Then delete the copy.

Never make up an id, a state, a title or a missing word. An item without an id has none, and that is no gap: it
gets one when its plan starts. What the records do not say stays unknown, in words, and you tell the person which
items those are.

When the line says that the files beside the list do not hold some of its lines, both were changed: add each
line it names to the file it belongs to, then run the apply again. When it says that an item's file is there
already and is no part of the list, read that file, and move it aside with `--move` when it is something else.

**A planning note that is not placed.** Its line lists the shifts it may be of, each with a command. Open the
note and those shifts' punch lists. When one filed shift matches by its title, its items or a link, run the
command the line gives for that shift. When none or several do, leave it.

**A filed folder that holds two shifts.** Give each shift a folder of its own in the archive, named as the
folders beside it are; when a name is taken, end it with `-shift-2`.

- Shifts in folders of their own inside it, such as `archive/<group>/runs/<shift>/`: move each one whole.
- Records of both mixed in one folder: leave the shift the folder is named for, and move each record of the
  other. Keep the same path inside the new folder, so `receipts/…` stays `receipts/…`, and take a receipt's
  evidence folder along with the receipt.
- A record of both shifts, such as one log or one page about the night: leave it in the old folder, and link it
  from the other shift's history entry.

**Two filings of one shift.** Move each record that only the second filing has to the same path in the first.
Then move what is left of the second, whole, into the first as `other-filing/`.

**Two copies of a record that differ.** Keep both, each with the shift it belongs to. When both are of one
shift, move the earlier copy beside the current one as
`<name>.earlier.<extension>`. A live copy that differs from the filed one goes into the filed folder the same
way, as `<name>.live.<extension>`; then run the repair again. A conflict that stops the whole migration is settled
the same way first. A setting with two values is not a record: ask the owner which one holds.

**Files in a folder that names no shift.** Move each to the shift its text or links name.

The preview names two kinds of link that it does not write again: one to a folder that ends empty, which
you point at the shift it means, and one inside evidence, which stays as it was found; name that one in
the entry's record gaps.

At the end run `ns migrate-state --apply` until it names nothing you can still settle: its last line says that the
migration is complete, or that what is left is only the entries and links below. Then run
`ns repair archive --check` and `ns doctor` once more. What they still name
is what the records do not settle: tell the owner in one line each what it is and what is missing.

## One entry per filed folder

A filed folder is a directory under the archive root (`ns path archive`) that holds a shift's
records: it has a `.shift-id`, a `contract.md`, or the `punch-list.md` of an earlier layout. That includes
a folder an older layout filed as `archive/<YYYY-MM-DD>/`. Live shifts are not filed folders.

The index is `history-index.md` at the archive root, in the shape the history index page gives.
`ns archive-receipts --index-missing` creates it, with that heading, when it is missing, and
renames an `index.md` that opens with `# Archived shifts` the way the history index page says.
Leave a `## Condensed history` section as it is.

For each filed folder the index does not already cover, that command writes one entry. An entry
covers a folder when its heading, its `evidence:` line or a link in it names that folder. The
folder's path, relative to the archive root, is on the `evidence:` line, so a later pass can see
the folder is covered. A folder that already has an entry keeps its text.

The entry's shape is the one in the history index page. The command fills every field from the
folder. A field the records do not hold reads unavailable. After that, add only what the records
do not hold: a pull request, a merge or a release on the `outcome:` line, and the names below.

Under that block, add two lines the index shape does not carry, because a person is not a field of it:

```text
decided: <who decided, or unknown>
ran: <who ran the shift, or unknown>
```

After the entries are written, run `ns pages`, as the history index page says.

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" pages
```

Native Windows: `& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1" pages`.

## Names

Names come from Git. Who decided is the `by` field of the decision file when it names someone;
otherwise the author of the commit that added that file. For a file the migration made from an entry,
that commit names who ran the migration, so who decided is not on record. Who ran the shift is the
author of the commits the shift log names. Read the author in the repository that tracks the file —
the project, or the receipts repository (`ns path receipts-repo`) when the file is tracked there:

```bash
git log -1 --format=%an -- <path>
```

Where no person is on record, ask once, for the whole move, and use that answer for every missing
name. When the owner is not in the session, write `unknown`. Do not ask once per gap. The answer goes
into the history entries only: the `by` field of a decision that names no person stays empty.

## Links and old paths

The script has already rewritten old paths written as plain text in the moved punch list, parking
lot and snag log. Leave those as it wrote them.

In every other moved Markdown file — receipts, the shift log, the drafting table, archived copies:

- Turn plain-text evidence into a link. A path or a file name written as text that names a file
  you can open becomes a markdown link to it, relative to the page. One you cannot open stays
  text, and the entry's record gaps name it.
- Update an old path written in that text to the path the file has now, relative to the page. A
  path that still resolves stays. Leave a fenced code block as written.

Then every link in the moved records resolves. Open each one and fix any that does not. A workspace
that had gaps ends with one history entry per filed folder, and no broken link.
