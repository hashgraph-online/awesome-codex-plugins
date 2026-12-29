# What History cleanup keeps and drops

The plugin's own choices. An owner who wants others copies this file into the workspace, edits it,
and names the copy in `archive.historyTemplatePath`; that copy is then used instead of this one.

## Keep

For every subject:

- every decision still in force, and every decision a later one replaced (in the detail, marked);
- every rejected option and its reason, so nobody proposes it again;
- every verification that a later change could break;
- every question no record answers, and every disagreement no record settles;
- the `Removed:` line under each subject's `Covers:` line: the date a path was deleted, the path, and where its facts now live.

Archive's entries in the history index stay as they are, their dates, `duration:` and
`usage:` lines included.

## Drop

- intermediate states a later record superseded within the same shift;
- text repeated across records;
- progress chatter and usage tables (each shift's totals stay in its index entry);
- timestamps that carry no decision; the date on a `Removed:` line stays;
- anything already true of the code that the code or Git history shows plainly.
