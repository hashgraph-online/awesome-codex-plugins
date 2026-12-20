# Resolved config — the diff of the config that will actually apply

## When it applies

An item that changes config, a plan, or a manifest.

## Evidence lines

- The resolved config diff in `plan.txt`.

## How to generate

Save the resolved config diff into `plan.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

The diff is the resolved config, not the unrendered source.

```evidence-check
files: plan.txt
min: 1
type: text
```

## Never

No secrets, tokens, or personal data. No rendered secret that the source had kept out of the file.
