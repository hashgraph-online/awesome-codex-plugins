# Keyboard — the key sequence and where focus moves

## When it applies

An item that changes keyboard navigation or focus.

## Evidence lines

- `receipts/<NN>-<slug>-<id>/accessibility.md` with the starting state, the key sequence, the order of focused controls, and where focus returns after dismissal.

## How to generate

Use the same viewport, sample data, and starting state on both revisions. Operate the path with the keyboard and record the sequence and outcomes in `receipts/<NN>-<slug>-<id>/accessibility.md`.

## How to verify

Replay the steps against the after revision. Focus reaches the intended control and returns to the documented target when the flow closes.

```evidence-check
files: accessibility.md
min: 1
type: text
```

## Never

Use sample data. No credentials or personal data in the transcript.
