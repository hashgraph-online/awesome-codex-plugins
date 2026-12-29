# Pre-Submission Technical Audit

Use this reference before submitting an experimental paper, or a major revision of one, whose results come from images, sensor signals, or a trained model. It orders the checks so that errors with many dependents are found first. Each step names the check and the condition that holds submission. The reasoning and examples live in the linked references.

## Triage By Dependency

List every open issue with the claims, figures, tables, highlights, and released files that depend on it, and work in descending order of dependents. A wrong scale, region, denominator, working fluid, or data split changes many numbers at once. Polishing their dependents first wastes revision rounds. A typical order:

1. geometry, spatial scale, and measurement region;
2. working fluid, properties, and facility parameters;
3. steady windows, energy balance, and uncertainty;
4. validation of each model-derived quantity, and the data split;
5. timing across modalities;
6. location of extrema and transitions, and claims that one signal tracks another quantity;
7. consistency of the public data and code release;
8. novelty against the cited prior work;
9. venue requirements and the submission package.

## 1. Geometry, Scale, And Measurement Region

- Trace each calibration constant, denominator, and region to the physical object it stands for: value, then image or sensor feature, then physical surface. A number audit that reproduces the value checks the arithmetic, not the last link. Check that link once, independently. See [Spatial Scale And Measurement Region](experimental-design-and-uncertainty.md#spatial-scale-and-measurement-region) and [Verify The Construct](result-change-and-construct-audit.md#verify-the-construct-not-only-the-arithmetic).
- Answer any question about what region or quantity was measured from the drawing, the raw data, or the operator, not from the manuscript's own methods text. Treat a question from the person who built the rig as a hypothesis to test. Apply the same rule to a region qualifier that a reviewer or an AI recommends, such as `near-wall`, `stagnation zone`, or `full field`.
- **Hold:** a scale or region that the rig builder has not confirmed is labeled provisional wherever it is used.

## 2. Facility Parameters And Operator Records

- Tabulate each facility parameter (dimensions, working fluid, heated or wetted area, heat-loss method) against the facility's prior papers, the operators' notes, and the dataset record. See [Reporting](experimental-design-and-uncertainty.md#reporting).
- Carry each condition flag in the notes into the methods or the exclusions, and explain each count mismatch across modalities.
- **Hold:** an unresolved disagreement in a parameter that scales a derived quantity.

## 3. Steady Windows, Energy Balance, And Uncertainty

- Define steady windows from the response variables and report the drift across each window. See [Plan The Experiment](experimental-design-and-uncertainty.md#plan-the-experiment), step 6.
- Close an energy balance for each state and read the sign pattern of the residuals. See [Thermal-Fluid Evidence Gates](experimental-design-and-uncertainty.md#thermal-fluid-evidence-gates).
- Propagate uncertainty to the reported quantities. See [Uncertainty Budget](experimental-design-and-uncertainty.md#uncertainty-budget).
- **Hold:** a window that fails its steadiness criterion is analyzed as steady, or heat flux is reported with neither a heat-loss treatment nor a cited characterization that applies to the facility.

## 4. Model-Derived Quantities

- Validate each reported quantity on its own: area or coverage, instance count, and instance size. Agreement in one does not validate the others.
- Map each labeled image to its source recording, report how many evaluation sources also contributed training images, and confirm from the training log which images trained the released checkpoint.
- Describe each baseline from its code.
- See [Machine Learning](model-verification-and-ml-credibility.md#machine-learning).
- **Hold:** a quantity reported as a result without its own validation, or a holdout metric described as generalization when the holdout shares sources with training.

## 5. Timing Across Modalities

- Use `synchronized` only for a common trigger or a measured clock offset with a stated uncertainty. See [Plan The Experiment](experimental-design-and-uncertainty.md#plan-the-experiment), step 5.
- Compare each record's duration with the analysis window it is paired with.
- **Hold:** the abstract or methods claim a timing relation that the acquisition records do not support.

## 6. Extrema, Transitions, And Tracking Claims

- For a claimed onset, identify the observation and criterion used to label each state. A jump used to define the event cannot independently validate detection by that signal. For a stepped experiment with a persistent transition, distinguish the last confirmed negative and first confirmed positive from the unknown onset between them. If the first observation is positive, report that onset was already reached by that observation.
- Test whether the top sampled states are distinguishable before reporting where a maximum or a transition occurs.
- Test a claim that a signal tracks a physical quantity against a baseline that uses only the controlled variables, and report counterexamples.
- See [Evidence Checks During Compression](technical-writing-analysis.md#evidence-checks-during-compression).
- **Hold:** a peak location or a tracking claim in the abstract, highlights, or conclusions without its test.

## 7. Corrections In Flight

When an audit step changes a definition, rerun the pipeline to reproduce the old outputs, recompute from the underlying masks or signals, build an impact table, and limit the revision to the edits the correction forces. See [Result-Change And Construct Audit](result-change-and-construct-audit.md).

## 8. Release Consistency

Compare the public dataset record and the code repository with the final paper, fact by fact, and cite the release version that matches the paper. See [Paper-Release Consistency](data-provenance-and-release.md#paper-release-consistency).

- **Hold:** the cited release contradicts the paper on any shared fact.

## 9. Novelty Against Cited Work

Read the full text of the closest prior papers already in the reference list. If any of them made the same comparison, state the specific advance instead of a gap. See [Literature Evidence Map](research-workflow-and-revision.md#literature-evidence-map).

## 10. Venue And Package

Read the venue's guide for authors when the target journal is chosen, not at the end. Hand the word and character limits, declarations, funding and data statements, and the source package to `manuscript-revision-submission.md` in the companion writing plugin.

## Record The Audit

Report each step as passed, open, or not applicable. For an open step, name the evidence that would close it and who can supply it. A step does not pass because the prose around it was softened.
