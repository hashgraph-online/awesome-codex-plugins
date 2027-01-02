# Schema — the schema diff, old and new when the change breaks callers

## When it applies

An item that changes a schema someone else calls.

## Evidence lines

- `schema.diff`, the schema diff. For a breaking change, the old shape and the new shape side by side.

## How to generate

Save the schema diff as `schema.diff` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`. For a breaking change, the diff shows both shapes.

## How to verify

The diff matches the sample. A breaking change shows both shapes, not only the new one.

```evidence-check
files: schema.diff
min: 1
type: text
```

## Never

No secrets, tokens, or personal data in the diff.
