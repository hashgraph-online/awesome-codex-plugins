# Sample — a request and the response it produces

## When it applies

An item that changes a request or a response someone else calls.

## Evidence lines

- `request.json` and `response.json`, a real call and the response it produces.

## How to generate

Save a sample request as `request.json` and a sample response as `response.json` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

The sample is a real request and the response it produces.

```evidence-check
files: *.json
min: 1
type: json
```

## Never

No secrets, tokens, or personal data in the sample. No live credential, session cookie, or real customer's payload.
