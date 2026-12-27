# Caption — the exact words of the post

## When it applies

An item that changes the words of a social post.

## Evidence lines

- `caption.txt`, the caption as published, including hashtags that are part of the message.

## How to generate

Copy the caption into `caption.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

The file matches the post character for character.

```evidence-check
files: caption.txt
min: 1
type: text
```

## Never

No secrets or personal data. No real person's name or handle.
