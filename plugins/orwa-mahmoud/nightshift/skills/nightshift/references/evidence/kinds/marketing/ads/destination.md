# Destination — the page the ad opens

## When it applies

An item that changes where an advertisement sends a person.

## Evidence lines

- `landing.png`, a capture of the page the ad opens, and the URL in `ad-copy.txt`.

## How to generate

Open the destination URL and capture the page as `landing.png` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`. Write the URL next to the words in `ad-copy.txt`.

## How to verify

The capture is that URL, and it is the page the item names.

```evidence-check
files: landing.png
min: 1
type: image
```

## Never

No account page, no session, and no personal data.
