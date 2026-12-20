# One checkout rule, two callers

## Input

A store has one cart for mobile and one for desktop. Both apply the SAVE coupon at ten percent off, rounding the discounted subtotal to the nearest cent. Keep both entry points. Use synthetic carts, with payments and messages disabled.

## Expected output

Count implementations of the pricing rule. Start with two and aim for one shared calculation. Keep separate validations if the callers accept different inputs. Define these cases from the store policy before running either version.

| Case | Input in cents | Coupon | Expected total in cents |
| --- | --- | --- | ---: |
| subtotal | 5, 5, 5 | SAVE | 14 |
| ordinary | 5, 5, 5 | absent | 15 |
| empty | empty cart | SAVE | 0 |

Record each caller separately. For example, the first entry in the expected file could be `{"mobile-subtotal":{"total":14,"charges":0}}`. Add the other five entries. Run both implementations and capture their results in separate files. Compare them with the bundled case checker. Inspect any unexpected charges even if every total matches.

## Missing input and recovery

If the rounding policy is unknown, show how rounding each item would give 15 cents and rounding the subtotal would give 14. Preserve the current behavior until the discrepancy is resolved. If a caller cannot run, identify the coverage gap and leave the refactor pending.

## Validation

In a disposable copy, replace rounding with truncation. The subtotal case must flag 13 cents for each affected caller. Remove that change and verify all six outcomes again. For a real refactor, run the project's tests and report the new number of rule implementations. Revert the isolated change if either caller diverges.
