# Localization — items that change text or formats for a locale

## When it applies

An item changes translated text, locale selection or fallback, plural rules, or the display of dates, numbers, or currency.

## Evidence lines

- `receipts/<NN>-<slug>-<id>/localization.md` with the before and after revisions, requested locale tags, affected message keys or formatters, and expected and observed output for each case.
- In that file, include one count per affected plural category, a missing translation case when fallback changes, and a default-locale case when a shared formatter changes.

## How to generate

Run the same route, command, or project test against both revisions with the same sample inputs. Record the steps or command, the requested locale, and the locale that supplied the result. Use fixed values and an explicit time zone when checking date or time formatting. Save the observations in `receipts/<NN>-<slug>-<id>/localization.md`.

## How to verify

Replay the recorded cases. Check placeholder substitution, plural forms, the locale selected for fallback, and the exact formatted value wherever the item changes them. Record any affected locale or case that was left untested.

```evidence-check
files: localization.md
min: 1
type: text
```

## Never

Do not include credentials, private messages, or personal data in the inputs or output. Use sample strings and values.
