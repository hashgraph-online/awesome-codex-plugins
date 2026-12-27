# Behaviour — the same result before and after a move

## When it applies

An item that moves or restructures code and leaves the behaviour the same.

## Evidence lines

- What stayed behaviour-identical, shown by the unchanged tests, a before/after output diff saved as `behaviour.diff`, or both.

## How to generate

When there is a diff, save it as `behaviour.diff` in the item's evidence folder, `receipts/<NN>-<slug>-<id>/`. The note of what moved belongs in the receipt.

## How to verify

The note names the move and the behaviour that stayed. It points at the tests that still pass or at the diff, and the diff shows the same result before and after.

## Never

No secrets, tokens, or personal data in the diff or the note.
