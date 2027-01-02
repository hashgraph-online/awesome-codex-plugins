# Counts — how many records existed before and after

## When it applies

An item that migrates, rewrites, or recounts stored records.

## Evidence lines

- The row or record counts before and after, of the same set, in `migration.txt`.

## How to generate

Count the rows or records before the migration and after it. Write both counts into `migration.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

Both counts are present and they are counts of the same set.

```evidence-check
files: migration.txt
min: 1
type: text
```

## Never

No secrets, tokens, or personal data. No dump of live rows.
