# Responsive — the same screen at each named width

## When it applies

An item that changes layout across widths.

## Evidence lines

- `before-<width>-<theme>.png` and `after-<width>-<theme>.png` at each named width. When the item names none, use 375 and 1280, in light and in dark.

## How to generate

Set the viewport to each width at 1× scale and capture before and after, in both themes. Save the PNGs in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

Every named width is present, in light and in dark. Nothing overflows the frame at the narrow width.

```evidence-check
files: *.png
min: 1
type: image
```

## Never

No secrets, tokens, or personal data in a screenshot.
