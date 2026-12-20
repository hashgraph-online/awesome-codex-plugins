# Creative — the image or video of the ad

## When it applies

An item that changes the picture or video of an advertisement.

## Evidence lines

- `ad.png` for a still, or `ad.mp4` for a video, of the advertisement as a person would see it.

## How to generate

Capture the finished creative at the size it runs, and save it as `ad.png` or `ad.mp4` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

The file is the creative the item changed, at the size it runs, with no placeholder.

```evidence-check
files: ad.*
min: 1
type: any
```

## Never

No secrets, tokens, or personal data in the creative.
