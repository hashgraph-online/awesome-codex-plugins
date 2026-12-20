# Links — the link check for the page that changed

## When it applies

An item that changes links on a page a reader opens.

## Evidence lines

- `links.txt`, the project's link check output for that page.

## How to generate

Run the project's link check and save its output as `links.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

The output is for the page the item changed, and a broken link the item claimed to fix is gone.

```evidence-check
files: links.txt
min: 1
type: text
```

## Never

No secrets, tokens, or personal data in the link check log.
