# Wording — the exact words the ad shows

## When it applies

An item that changes the words of an advertisement.

## Evidence lines

- `ad-copy.txt` with the exact words, and the claim they make.

## How to generate

Copy the words as shown, including the claim, into `ad-copy.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

The file matches the creative character for character, and the claim is one the landing page supports.

```evidence-check
files: ad-copy.txt
min: 1
type: text
```

## Never

No secrets or personal data. No claim the landing page does not show.
