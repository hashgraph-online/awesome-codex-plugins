# What History cleanup keeps and drops

What Organize History and History Cleanup follow when they condense finished shifts. These rules decide
only what the condensed history keeps: they never approve a deletion, and they cannot drop a `Removed:`
line. A project can add extra rules on top of them, or use its own copy in their place, in the app's
Settings or with `ns history-rules`.

## Keep

For every subject:

- every decision still in force, and every decision a later one replaced (in the detail, marked);
- every rejected option, with what was tried, the measured result, how it was measured and why it stopped. Mark the reason open (weak or out of date), conditional (true only while something named holds) or closed (clear and proven). Only a closed reason stops a new try.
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
