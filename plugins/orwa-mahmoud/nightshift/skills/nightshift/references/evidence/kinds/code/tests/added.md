# Tests added — the tests this item added and the behaviour each covers

## When it applies

An item that adds or changes a test.

## Evidence lines

- `tests-added.txt` names each test that was added or changed and the behaviour it covers.

## How to generate

Name each new or changed test and the behaviour it covers. Write that list into `tests-added.txt` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`.

## How to verify

Every new or changed test is named, and each name is paired with the behaviour it covers.

```evidence-check
files: tests-added.txt
min: 1
type: text
```

## Never

No secrets, tokens, or personal data in the test name or the fixture.
