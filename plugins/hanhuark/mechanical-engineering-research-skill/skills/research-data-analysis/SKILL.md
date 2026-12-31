---
name: research-data-analysis
description: Design and analyze engineering experiments or simulations using baseline cases, hypothesis-driven DOE, traceable data processing, defensible plots, uncertainty, and validation. Use for CFD, laboratory data, ML workflows, parameter studies, or research code.
---

# Research Data Analysis

## Purpose

The researcher defines the purpose, central question, and any hypothesis, independently checks the evidence, and owns the conclusions. Support learning if the researcher cannot yet evaluate the method. Trace results to reproducible steps and identify what remains unverified.

For underspecified research or an explicit interview request, follow the [research interview](references/human-directed-research.md) before analysis. Ask one batch at a time for up to three rounds, then summarize the plan and wait for explicit confirmation. Reuse prior decisions and proceed directly on well-defined tasks.

Produce understanding, not an exhaustive parameter sweep. Use a detailed baseline case to demonstrate the measurement/model chain, then choose experiments or simulations that can prove or disprove a stated hypothesis.

## Route To References

- For baseline-first DOE, figure discussion, and technical analysis structure, read `references/technical-writing-analysis.md`.
- For reproducible research code and data pipelines, read `references/research-coding.md`.
- For AI/ML-assisted thermal-fluid analysis, read `references/ai-tools-thermal-fluids.md`.

## Hypothesis-Driven DOE

1. Start with the researcher's mechanism and falsifiable prediction. For exploratory work, use the researcher's question and label any emerging hypothesis as a proposal.
2. Define a baseline with detailed diagnostics, data reduction, uncertainty, and expected limits.
3. Select contrast cases that isolate mechanisms, including controls or negative cases when informative.
4. Define response variables, sampling, replication, exclusions, and statistical/physical decision criteria before inspecting outcomes.
5. Report what each possible outcome would mean. A useful DOE advances understanding whether the hypothesis is supported or rejected.

Do not multiply arbitrary levels of independent parameters simply because computation or test time is available. Use broad sweeps only when exploration, optimization, surrogate construction, or response-surface estimation is itself justified.

## Data And Plots

Preserve raw-data provenance, units, calibration and preprocessing steps, scripts/environment, deterministic inputs, and versioned outputs. Build plots around comparisons that test the hypothesis. Show uncertainty, sample size or repeat count where relevant, and avoid visually implying precision beyond the measurement or model.

For ML, split data by experimental condition, video, specimen, or run when adjacent observations are correlated; distinguish predictive performance from physical validation and domain-transfer performance.

Before reporting where a maximum or transition occurs among sampled states, test whether the top states are distinguishable and report a bracket when they are not. Before claiming that a signal tracks a physical quantity, compare it with a baseline that uses only the controlled variables. See [technical-writing-analysis.md](references/technical-writing-analysis.md#evidence-checks-during-compression).

## Verification before release

For updated definitions or results, pass source rows, approved definitions, data split, precision and every affected location to research-result-verification if installed. Otherwise trace dependencies manually. For a calibration change, check baseline and reference labels as well as predictions. Check statistical independence at the level of experiments, specimens or simulations before treating frames as replicates.

For a trusted PDF or SVG with PyMuPDF available, run `python scripts/check_export.py FIGURE --width-mm 85 --min-pt 6 --labels "Panel A" "Time"` from this skill, substituting the journal's actual display width and minimum label size. The example sizes are adjustable. This optional local check renders each page and looks for missing text, small fonts and possible clipping. Exit 1 requires review and 2 indicates the file or check was unavailable. Text extraction can miss cropped content, raster labels or outlines. Inspect a real final-size rendering for alignment, collisions, colors and correct scales. If the dependency is absent, use an available viewer and disclose the manual checks.
