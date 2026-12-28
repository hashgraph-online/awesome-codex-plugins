# Undo — the steps that reverse the change

## When it applies

An item that changes config or infrastructure and can be undone.

## Evidence lines

- The steps that undo the change, in `plan.txt`.

## How to generate

Write the undo steps into `plan.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

The steps reverse this change.

```evidence-check
files: plan.txt
min: 1
type: text
```

## Never

No secrets, tokens, or personal data in the undo steps.
