# Rollback — the command that undoes the migration

## When it applies

An item that migrates stored records and can be undone.

## Evidence lines

- The rollback command, and the migration's own output, in `migration.txt`.

## How to generate

Keep the migration's own output. Write that output and the rollback command into `migration.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

The output is the migration's, not a paraphrase. The rollback command is the one that undoes this migration.

```evidence-check
files: migration.txt
min: 1
type: text
```

## Never

No secrets, tokens, or personal data in the output or the rollback command.
