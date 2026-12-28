# Bring old records up to date

What to fill in after records moved. The index and its entry shape are in
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/history/history-index.md`, called the history index page below.

`ns migrate-state --apply` moves the files. It rewrites links that would
break, and it rewrites old paths written as plain text in the punch list, the parking lot and the
snag log. When that apply moved or rewrote a record, its last line says to follow the Archive skill's section of this name. Do
it once, then. A preview changes nothing, so there is nothing to fill in.

History cleanup runs these steps first for a filed folder that has no history entry. The same
steps, for that folder.

The script does not write history, and it does not guess a name or a figure. You do, from the
records and from Git. A figure nobody recorded reads `unavailable`. Never invent a count, a time
or a total.

## One entry per filed folder

A filed folder is a directory under the archive root (`ns path archive`) that holds a shift's
records: it has a `.shift-id`, or a `punch-list.md`. That includes a folder an older layout filed
as `archive/<YYYY-MM-DD>/`. Live runs are not filed folders.

The index is `history-index.md` at the archive root, in the shape the history index page gives. Create
it, with that heading, when it is missing. Rename an `index.md` that opens with `# Archived shifts`
the way the history index page says. Leave a `## Condensed history` section as it is.

For each filed folder the index does not already cover, write one entry. An entry covers a folder
when its heading, its `evidence:` line or a link in it names that folder. Put the folder's path,
relative to the archive root, on the `evidence:` line, so a later pass can see the folder is
covered. A folder that already has an entry is updated in place, not added again.

The entry's shape is the one in the history index page. Fill every field from the folder. Where a field
lists more than one place, use the first that has it:

- **objective** — the punch list's title, then the Goal line of its contract.
- **contracts** — the item ids in that punch list.
- **verification** — the filed shift policy's verification profile, then the Gates section.
- **sources** — the receipts and the evidence folder in that shift folder.
- **limits** — the filed shift policy, then the contract.
- **host, work target, mode** — the filed shift log, then `run/work-target` and `run/work-mode`.
- **branch, and the commit it started from** — Git, on the branch the shift log names.
- **outcome** — the punch list's ticks; Git for a pull request, a merge or a release.
- **evidence** — the paths under the archive root that the folder's receipts name, including this folder.
- **commits** — Git: the count and the tip on that branch.
- **duration** — the shift log's first and last lines, then the morning page.
- **usage** — the morning page's Time and tokens section.
- **ending** — the shift log, then `.ended`, then `STOP`.
- **record gaps** — what of the above is missing or unreadable.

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
otherwise the author of the commit that added that file. Who ran the shift is the
author of the commits the shift log names. Read the author in the repository that tracks the file —
the project, or the receipts repository (`ns path receipts-repo`) when the file is tracked there:

```bash
git log -1 --format=%an -- <path>
```

Where no person is on record, ask once, for the whole move, and use that answer for every missing
name. When the owner is not in the session, write `unknown`. Do not ask once per gap. A decision
that names no person gets `by` from the same answer.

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
