# Result-Change And Construct Audit

Use this reference when a revision materially changes a result's magnitude, direction, ranking, class membership, mechanism, or claim strength.

## Preserve The Comparison

Record the old and new:

- source data version and checksum;
- code commit or script version;
- equation, construct, denominator, weighting, threshold, and preprocessing;
- units, system boundary, reference state, and sign convention;
- sample inclusion/exclusion and missing-data handling;
- output table, figure, and manuscript claim.

Do not overwrite the prior output until the cause is understood and the comparison is recoverable.

## Verify The Construct, Not Only The Arithmetic

A number audit re-derives a value from the stated definition, so it passes even when the definition is wrong. For each calibration constant, denominator, and region definition, write the chain from the value to the image or sensor feature to the physical object, and check the last link once by independent evidence: metadata, the drawing, a second feature, the operator, or a physical-plausibility bound. Mark the audit row `arithmetic verified, construct unverified` until that check passes.

Synthetic example: three audits of an IR heat-sink study reproduce an emissivity of 0.95 from the paint datasheet, but the plate carried a different paint with an emissivity of 0.88. One thermocouple under the IR field would have shown the 4 K bias.

## Attribute The Change

Separate contributions from:

1. new or corrected source data;
2. code or parameter changes;
3. unit, sign, coordinate, ordering, or join corrections;
4. changed assumptions, thresholds, or sensitivity choices;
5. changed construct, denominator, boundary, or definition;
6. stochastic variation or model retraining;
7. plotting, rounding, or presentation only.

Use controlled reruns where possible so one factor changes at a time.

When a correction changes a definition, such as a scale, denominator, or region, first rerun the pipeline and reproduce the old outputs exactly. Then recompute with the corrected definition from the underlying masks or signals. Do not convert old results with a single ratio: a ratio assumes the new region holds all of the signal, and methods differ in how much signal falls outside it, so a ratio can misstate or reorder the comparison. Use a ratio only as a labeled sensitivity estimate.

## Plausibility Checks

Compare old and new results against:

- dimensional consistency and order of magnitude;
- mass, energy, momentum, or species conservation;
- limiting cases and expected monotonicity;
- accepted correlations, theory, benchmark data, or prior observations;
- uncertainty, repeatability, and sensitivity ranges;
- neighboring records or conditions in the same dataset.

Allow physically or mathematically legitimate zero and negative values. Do not impose generic positivity checks without understanding the quantity and sign convention.

## Propagate The Change

Before editing text, build an impact table of every quantity, statistic, grouping, figure, caption, highlight, graphical abstract, nomenclature entry, and dataset field that depends on the changed definition, and of those that do not. Statements that bin, threshold, rank, or compare by the changed quantity can change meaning, not only digits; recompute group membership for each of them. Leave invariant results untouched: counts under a length rescale, and rank correlations under a monotonic rescale.

Limit a correction-driven revision to the edits the correction forces, each traced to a row of the impact table. Start from the author's latest version, and deliver optional improvements separately as paste-ready suggestions. Style edits mixed into a measurement correction hide which changes are scientific and slow the author's verification.

## Reporting

Explain whether the change is a scientific result, a corrected error, a revised definition, or a presentation change. Do not describe two values as a trend when the underlying construct changed.

Bind headline values in the abstract, text, tables, captions, and conclusions to generated machine-readable outputs or a claim manifest when feasible. Add regression tests for values that must remain synchronized.

If the root cause remains unresolved, keep the result provisional and state the next diagnostic rather than selecting the more convenient version.
