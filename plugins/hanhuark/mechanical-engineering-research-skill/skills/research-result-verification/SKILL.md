---
name: research-result-verification
description: Trace reported engineering quantities to computed results after a calibration, denominator, data split, model or analysis change. Check dependent figures, tables and manuscript claims.
---

# Research result verification

Use the author's accepted definition and approved data version. Keep the original data, code and manuscript immutable. If the definition or reference surface is disputed, compare alternatives and report the decision needed before applying a correction.

1. Record the quantity, population, geometry or denominator, unit, time basis, aggregation, uncertainty basis, calibration, source version, code revision and display precision. Identify baseline, holdout and annotation dependencies. Check dimensions, one independent calculation and the limiting behavior.
2. Recompute from unrounded inputs. A changed pixel scale can change lengths and areas by different factors. A changed mask or denominator can require reprocessing each sample, each baseline and the reference labels. Recompute errors and intervals before aggregating. Preserve measured, derived and assumed quantities separately.
3. Inventory every occurrence in the abstract, body, tables, figure source, exported panels, captions, conclusions and supplements. Extract the displayed values independently from those artifacts. Record unavailable labels as unresolved. Never populate observations by copying expected results.
4. Run [the comparison](scripts/verify_results.py) on the approved source table and the extracted bindings. Review changed dependencies even when the printed value is unchanged. A missing row cannot establish that a claim disappeared intentionally. Reconcile the inventory with the actual rendered artifacts and review direction, sign, population and attribution.
5. Return the prior and current values, reason for each discrepancy, source row, affected locations, independent checks performed and unresolved questions. Pass the report and approved bindings to scientific-writing when available. Apply only the requested corrections. Repeat the check on the final export.

## CSV interface

Run `python scripts/verify_results.py results.csv displayed.csv --before previous-displayed.csv` from this skill. Omit the optional prior file for a first audit. Input is UTF-8 with headers. The [source](assets/results.csv) and [bindings](assets/result-bindings-v1.csv) examples are synthetic.

Use stable result IDs for one quantity and population, and one persistent claim ID per occurrence even if its location moves. Source rows include a reproducible table and row locator. Bindings preserve the approved reporting context for each occurrence. Use explicit values such as 'none' or 'dimensionless' where appropriate. Version identifies the source snapshot. Use a signed decimal number without separators. Supply a separate unit and the number of displayed decimal places. The checker uses nearest decimal with ties to even. Convert other conventions explicitly before checking. Exit 1 indicates review items, 2 invalid inputs. A clean result covers only these rows. Review omitted occurrences, plot data and scientific interpretation separately.

For changes between two rates, optional source columns `from_percent` and `to_percent` accept endpoints on the 0–100 scale. The checker recomputes the signed difference in percentage points or relative change in %. A change from 80 to 85 is 5 percentage points or 6.25% relative. A zero baseline makes the relative change undefined.
