# Messages — the text a locale shows, before and after

## When it applies

An item that changes translated text, locale selection, or fallback.

## Evidence lines

- `receipts/<NN>-<slug>-<id>/localization.md` with the before and after revisions, the requested locale tags, the affected message keys, and the expected and observed output.

## How to generate

Run the same route, command, or test against both revisions with the same sample inputs. Record the requested locale and the locale that supplied the result in `receipts/<NN>-<slug>-<id>/localization.md`.

## How to verify

Placeholder substitution and the locale selected for fallback match the item. A missing translation is included when fallback changes.

```evidence-check
files: localization.md
min: 1
type: text
```

## Never

No credentials, private messages, or personal data. Use sample strings.
