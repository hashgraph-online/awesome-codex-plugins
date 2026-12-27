# Walkthroughs

Read this when the item you start is a walkthrough.

A walkthrough is one open box that stays open while a scan → fix → re-scan loop runs. It ends only
at its declared condition:

- **Coverage hunt** — write meaningful tests until quitting time. Coverage is a tripwire, never a
 target; no padding, exclusions need a reason.
- **Defect hunt** — review, dedupe against the snag log, fix behind the gate, re-review. Stop when a
 full pass finds nothing NEW (converged) or at quitting time. **Zero new findings is success** —
 stop even with time on the clock.
- **Product evolution (standing loop)** — understand the product, research its space, rank an
 evidence-backed opportunity map, and build the strongest complete improvements that fit the
 clock on an isolated branch or, in artifact mode, inside the persistent folder. Lint and tests verify the work; they do not choose the roadmap.
 Small fixes through substantial features are valid, but the shift never merges itself and never
 leaves a half-built production path. The single `building` opportunity is the continuation
 record: read it first on resume and keep its completed work, rejected paths, exact next action,
 and remaining verification current at meaningful boundaries. Only quitting time ends the item.

Log one line per cycle to `$SHIFT/runtime/shift-log.md`. A cycle that finds
nothing new is success, not idleness.
