# Formats — plurals, dates, numbers, and currency

## When it applies

An item that changes plural rules or how a date, number, or currency is displayed.

## Evidence lines

- In `receipts/<NN>-<slug>-<id>/localization.md`, one count per affected plural category, and a default-locale case when a shared formatter changes. Dates use a fixed value and an explicit time zone.

## How to generate

Run the formatter against both revisions with fixed values. Record the expected and observed output in `receipts/<NN>-<slug>-<id>/localization.md`.

## How to verify

Plural forms and the formatted value match the item. Any locale left untested is named.

```evidence-check
files: localization.md
min: 1
type: text
```

## Never

No credentials or personal data. Use sample values.
