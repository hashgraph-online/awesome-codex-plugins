# Data pipelines — an item that loads or transforms data in batches

## When it applies

The item loads files, extracts or tables on a schedule, or builds one table from others, and a
rerun, a later day or a reader depends on what it wrote.

## Cases

- **Stale success marker** — a rerun fails after it starts overwriting, and the marker or status
  row from the earlier run still says the data is complete.
- **Incomplete delivery** — a file that is missing, still being copied, or short of the row count
  its sender states.
- **Changed columns** — the source adds, drops, renames or reorders a column without notice.
- **Earlier day reloaded** — a past day is loaded again: its file has the columns of that day, and
  every other day's loaded rows must stay as they were.
- **Same data twice** — one file sent under two names, or two rows whose keys differ only by a space
  or letter case, and whether the source means one key by them.
- **Values lost in conversion** — a value that will not convert becomes null, so the row count
  still matches and the total does not.
- **Late or corrected data** — a change to a day already loaded, older than the window the load
  looks back over, and the tables already built from that day.
- **Withdrawn at the source** — a record deleted or recalled upstream while its copies stay live
  downstream.

## Example lines

- WHEN a new day's file holds 900 of the 1,000 rows its sender states THEN it is named and the day reads as incomplete
- WHEN a rerun of a loaded day fails halfway THEN the day holds exactly its earlier rows or reads as incomplete
- WHEN 3 March is reloaded without the column added on 4 March THEN it is replaced and 4 March's rows are unchanged
- WHEN one amount in the file is "12.50x" THEN the load reports one failed value, not a silent null
- WHEN a correction to 4 March arrives in May THEN March's total is the sum of all its days, as corrected
