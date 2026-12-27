# Screenshots — a still of the screen before and after

## When it applies

An item that changes what a person sees, and a still image is enough to judge it.

## Evidence lines

- Before and after screenshots at the widths the item names, in light and in dark. When it names none, use 375 and 1280. Files: `before-<width>-<theme>.png` and `after-<width>-<theme>.png`.

## How to generate

Capture the viewport at each width at 1× scale, before and after, in light and in dark. Save the PNGs in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`. Capture the full page only when the item is about the whole page. Delete retakes.

## How to verify

Open every image. Both themes are there. Nothing overflows the frame and no placeholder text remains.

```evidence-check
files: *.png
min: 1
type: image
```

## Never

No secrets, tokens, or personal data. No live session and no real person's name or message.
