# Visual change — the after state is the change the item describes

## When it applies

An item whose result is judged by looking at the screen after the change.

## Evidence lines

- The after screenshots (`after-<width>-<theme>.png`) beside the before shots, light and dark.

## How to generate

Capture before and after at the named widths and both themes, viewport at 1×, into the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

The after state is the change the item describes. No placeholder text remains, and nothing overflows the frame.

```evidence-check
files: after-*.png
min: 1
type: image
```

## Never

No secrets, tokens, or personal data. No live session.
