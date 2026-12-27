# Plan — the plan or dry-run output

## When it applies

An item whose change is shown by a plan or a dry run.

## Evidence lines

- The plan or dry-run output from the command the item names, in `plan.txt`.

## How to generate

Run that command and save its output into `plan.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

The output is from the command the item names.

```evidence-check
files: plan.txt
min: 1
type: text
```

## Never

No secrets, tokens, or personal data in the plan output.
