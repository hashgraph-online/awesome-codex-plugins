# Snippet — the title and description a result shows

## When it applies

An item that changes the title or description a search result shows for a page.

## Evidence lines

- `snippet.txt` with the query, the title, and the description as shown.

## How to generate

Record the query, the title, and the description into `snippet.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

The title and description match what the item set on the page.

```evidence-check
files: snippet.txt
min: 1
type: text
```

## Never

No personal data and no query that contains a secret.
