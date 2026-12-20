# Findings — each scan result and what was done with it

## When it applies

An item that changes what a scan finds, or how a finding is disposed.

## Evidence lines

- `scan.txt` with the scan command, its output, and one disposition per finding: fixed, accepted with a reason, or not applicable.

## How to generate

Run the scan command the item names. For each finding, record one disposition. Write that into `scan.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

The command and the output are both in the file. Every finding has one of those three dispositions, and an accepted finding has its reason next to it.

```evidence-check
files: scan.txt
min: 1
type: text
```

## Never

No secrets, tokens, or personal data in the scan output. Redact a credential, a cookie, or a real person's data before the file is written.
