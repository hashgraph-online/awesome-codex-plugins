# Model Verification And ML Credibility

Use this reference for CFD, numerical models, reduced-order models, surrogates, digital twins, scientific ML, and data-driven prediction.

## Separate Four Questions

1. **Solver convergence:** Did the iterative or time-marching calculation settle to the stated tolerance?
2. **Numerical verification:** Are discretization, domain, time-step, and implementation errors controlled?
3. **Model validation:** Does the model reproduce independent evidence within a defined regime and uncertainty?
4. **Use validity:** Is the proposed prediction, optimization, or decision inside the validated domain?

Do not use one of these as evidence for another.

## CFD And Numerical Models

Record governing equations, closure models, geometry, mesh and mesh version, boundary/initial conditions, property models, solver settings, convergence criteria, and outputs.

Check:

- residual histories and convergence of monitored engineering outputs;
- mass, energy, species, and momentum imbalance as applicable;
- mesh quality, near-wall treatment, `y+`, and thermal wall resolution;
- grid, domain, and time-step independence;
- iterative versus discretization error;
- Richardson extrapolation or GCI when appropriate;
- sensitivity to turbulence, multiphase, radiation, contact, and property models;
- analytical bounds, canonical benchmarks, correlations, or experiments;
- validation metrics and the regime over which validation applies.

Do not call a geometry optimal unless the objective, constraints, design variables, search domain, and penalties such as pumping power are defined.

## Reduced-Order Models And Surrogates

Record state variables, parameter bounds, sampling design, retained modes or basis, energy criterion, reconstruction error, stability, and online validity checks. Separate interpolation from extrapolation. Compare against a cheaper analytical or empirical baseline when available.

Test held-out geometries, operating paths, mesh families, or simulation families rather than random rows from the same trajectory. Record the exact parameter order at every file, API, and model boundary.

## Machine Learning

Define the physical task and why ML is needed. Then verify:

- raw input, labels, preprocessing, and data lineage;
- grouped train/validation/test splits by independent experiment, video, sample, facility, geometry, fluid, pressure, surface, operating path, or simulation family;
- leakage through repeated frames, overlapping windows, duplicates, normalization, feature extraction, or preprocessing fitted on all data;
- simple and physics-based baselines;
- ablations that isolate the claimed contribution;
- error by physical regime and at important thresholds;
- calibration and uncertainty where decisions depend on confidence;
- interpolation versus extrapolation and domain shift;
- conservation, bounds, monotonicity, symmetry, or other physical constraints;
- failure cases, random seeds, environment, data version, and model version.

For a segmentation or detection model used as a measurement instrument, also check:

- **Which pixels enter each score.** Distinguish the input crop, the physical measurement region, and the region used for each metric. For a given metric, verify that the reference and every method use the same valid pixels in each image. Record whether clipping precedes object filtering, counting, or sizing. Test an object that crosses the boundary and one entirely outside it.
- **Whether area errors cancel.** For binary coverage on N valid pixels, compare the absolute area-fraction error |FP - FN| / N with the fraction of pixels classified incorrectly (FP + FN) / N. FP and FN count false positives and false negatives. Compute both per image before averaging with the same weights. If they differ materially, inspect where the two errors occur on paired images and masks.
- **Each reported quantity on its own.** Validate area or coverage, instance count, and instance size separately. Split, merged, and overlapping instances keep the union area while changing the count and the size, so a small area error says nothing about the count. Compare predicted and annotated counts and size distributions image by image, sweep the score threshold for all of them together, and state how a cluster is counted and how an image with no annotated objects is scored. Rerun each physical trend, such as a count maximum, at the other defensible thresholds.
- **Where the labeled images came from.** Map each labeled image to its source recording, run, or specimen, by metadata or by matching crops to raw frames, and report how many evaluation sources also contributed training images. An interleaved split within the same recordings measures reconstruction, not generalization to new recordings. Document the sort key behind any split.
- **Which images trained the released checkpoint.** Confirm from the training log or configuration, not from memory or a README. If the released weights were trained on every labeled image, every holdout metric computed with them is a training metric.
- **Where the threshold came from.** Choose operating thresholds on data outside the evaluation set, or label a threshold chosen on the evaluation set as post hoc.
- **What the baselines actually do.** Describe each baseline from its code: preprocessing, features, and the data used to fit or tune it. An explanation of why the new method wins must name a capability the baseline lacks; `uses spatial context` fails when the baseline already applies neighborhood filters.

Synthetic example: in dropwise condensation, coverage error is 0.4%, but the model predicts 1.7 times as many drops as annotated, because large drops split into two or three instances. The reported drop-density peak disappears at a higher score threshold.

Use labels such as AI, predictive, validated, causal, or physics-informed only when the implemented method and evidence support them. A screening index, geospatial integration, reduced-order calculation, or rules engine is not automatically AI.

## Claim Gate

Match claim strength to evidence:

- **Demonstration:** the workflow runs on representative cases.
- **Verification:** implementation and numerical behavior meet defined checks.
- **Validation:** independent evidence supports the model in a stated domain.
- **Generalization:** performance persists across meaningful held-out conditions.
- **Deployment readiness:** inputs, drift, monitoring, failure handling, and user decisions are controlled.

Report what the model enables physically or practically. Accuracy alone is not the scientific contribution.
