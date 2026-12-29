# Coverage — the coverage change for the files this item touched

## When it applies

An item whose delivery is shown by a test, and the project already reports coverage.

## Evidence lines

- The coverage change for the touched files, from the project's own coverage command, in `coverage.txt`.

## How to generate

Run the project's coverage command. Record the change for the touched files, not a repository-wide claim, in `coverage.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

The figure is the change for the touched files. It names the command that produced it.

```evidence-check
files: coverage.txt
min: 1
type: text
```

## Never

No secrets, tokens, or personal data in the coverage log.
