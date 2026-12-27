# Announcement — the name, role, state, or spoken output that changed

## When it applies

An item that changes an accessible name, role, state, or announcement.

## Evidence lines

- In `receipts/<NN>-<slug>-<id>/accessibility.md`, the affected element or spoken output, the browser, and for speech the assistive technology and versions.

## How to generate

Inspect the affected element in the accessibility tree, or repeat the path with the named screen reader. Record the observed name, role, state, or announcement in `receipts/<NN>-<slug>-<id>/accessibility.md`.

## How to verify

The observed name, role, state, or announcement matches the item. Any untested browser or assistive technology is named.

```evidence-check
files: accessibility.md
min: 1
type: text
```

## Never

No credentials or personal data in the accessibility tree export or the transcript.
