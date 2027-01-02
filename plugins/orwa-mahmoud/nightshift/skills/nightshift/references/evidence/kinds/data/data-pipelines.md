# Data pipelines — items that change what a batch load or transform writes

## When it applies

An item that changes code which loads data in batches or builds one table from others, including a rewrite meant to write the same rows. A one-off change to stored records takes `data-or-migration` instead.

## Evidence lines

- `pipeline-output.txt`: the old and new code, each starting from the same tables with earlier days loaded, then running two loads. First, a new day with an order number an earlier day already used, to show whether each day keeps its own row. Then a corrected copy of an earlier day, one row changed and one withdrawn, to show what happens to those two rows and to every other day.
- In `pipeline-output.txt`, the old output against the new, for every table either version writes, all days included: its row counts and the keys that repeat; the rows added, removed, changed and unchanged by full key, such as day and order number; the changed rows per column, empty against filled included; and a reason for every difference.
- In `pipeline-output.txt`, how many input rows the change affects or, for a rewrite, how many hit each case the old code handles, such as a repeat or an amount that will not convert.
- In `pipeline-output.txt`, the row count and one total, such as the sum of the amounts, in the output and in the latest copy of all the input, read without the load's own code, with the rows left out counted and summed by reason.
- In `pipeline-output.txt`, a second full run of the new code on the same input: every table keeps its row count, then 0 added, 0 removed, 0 changed.

## How to generate

Use fixtures or made-up rows, in a local database or folder for each version. For a load by day, keep the loaded days and both loads on the evidence line, with the reused number, the changed row and the withdrawn row, even when the item never mentions them: they show damage the item did not intend. For a table built whole from others, build it, change the source tables (a row changed, one removed, one added) and build it again. Name any column left out because it differs on every run, such as a load time.

For a table that sums rows up, count the groups in the input, such as shops and days. With no earlier code, say so and give the other parts. Where a repeat is meant to add rows, give the expected figure. Save the commands and figures as `pipeline-output.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

Unchanged, changed and removed rows add up to the old output; unchanged, changed and added rows to the new one. Each reason comes from the item and is true of its row. Zeros count only when the input holds rows the change affects or, for a rewrite, each case it must keep. Input and output differ only by the rows counted as left out.

```evidence-check
files: pipeline-output.txt
min: 1
type: text
```

## Never

No rows from a live table, and no secrets, tokens or personal data. No run against a shared or production database.
