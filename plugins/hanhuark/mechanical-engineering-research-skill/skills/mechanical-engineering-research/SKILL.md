---
name: mechanical-engineering-research
description: Apply source-aware mechanical-engineering judgment to research, analysis, coding, writing, teaching, research identity, and release work. Use for thermal-fluid systems, heat transfer, fluid mechanics, thermodynamics, HVAC, energy systems, turbomachinery, piping, multiphase flow, experiments, correlations, CFD, reduced-order models, AI/ML, uncertainty, engineering datasets, literature reviews, citations, manuscripts, reviewer revisions, Overleaf packages, figures, proposals, research software, reproducibility, public releases, engineering teaching materials, or a research-project logo and visual identity.
---

# Mechanical Engineering Research

## Human Direction Before Research

Apply these requirements before routing substantive research to a specialist.

1. **Independent judgment.** The researcher must be able to explain the method, evaluate correctness independently, and defend the conclusions. Unexpected results are welcome. If the field is unfamiliar, support learning with authoritative texts, primary evidence, and worked checks. Keep scientific conclusions provisional until the researcher can assess them.
2. **Human ownership.** The researcher defines the purpose, central concept, and any hypothesis. Recover that blueprint from the request and available project context. Label AI suggestions as proposals. The researcher decides whether to adopt them, owns the final interpretation, and remains accountable for the conclusions.

For an underspecified research request or an explicit request to be interviewed about a study, follow the [research interview](references/human-directed-research.md) **before starting work**. Ask one batch at a time for up to three rounds, adapting to the answers. Summarize the specific plan and wait for explicit confirmation before executing it. Otherwise proceed directly on well-defined tasks, including routine edits. Never substitute assumptions for missing scientific direction.

During execution, trace consequential results to original evidence and reproducible steps. Verify them in proportion to risk and give the researcher a practical independent check, such as a source locator, a hand calculation, or an experimental benchmark. For unfamiliar methods or planning a verification, see [independent checks](references/human-directed-research.md#keep-the-result-independently-checkable). Distinguish checks actually performed from checks awaiting human review. Agreement between AI systems alone does not validate a result.

## Skill Suite

Use this skill as the cross-cutting coordinator when a request spans multiple research activities. For a focused deliverable, use the specialist skill that owns it:

- [thermal-fluid-analysis](../thermal-fluid-analysis/SKILL.md): thermal-fluid physics, experiments, CFD, correlations, uncertainty, scaling, and design tradeoffs.
- [research-data-analysis](../research-data-analysis/SKILL.md): baseline cases, hypothesis-driven DOE, reproducible analysis, plots, CFD/experimental data, and ML evaluation.
- [research-result-verification](../research-result-verification/SKILL.md) for a calibration change or comparison of source results with figures and reported values. If unavailable, trace each dependency using the [result-change audit](references/result-change-and-construct-audit.md).
- [research-slide-design](../research-slide-design/SKILL.md): research talks, posters, visual logic, speaker notes, and presentation QA.
- [research-schematic-design](../research-schematic-design/SKILL.md): publication-quality editable facility, mechanism, workflow, and graphical-abstract schematics.

The writing skills live in the companion [Scientific Writing Skills](https://github.com/hanhuark/scientific-writing-skills) plugin: `research-writing-literature` for literature synthesis, citations, manuscript sections, and figure discussion; `research-proposal-development` for solicitation-aligned proposals; `reviewer-author-loop` for iterative critique, revision, and re-review; and `research-mentor-review` for student-facing feedback. Use them for the writing process when that plugin is installed, and keep this skill responsible for thermal-fluid validity, evidence class, and claim support.

The coordinator retains the evidence and integrity gates below. Do not load all specialist skills by default; select the smallest combination that fits the actual deliverable.

For a substantial manuscript, review article, proposal, thesis chapter, or major revision, use the integrated workflow in [research-workflow-and-revision.md](references/research-workflow-and-revision.md). It coordinates the specialist skills around a shared evidence map, narrative architecture, revision roadmap, and final verification. Do not force a focused task through the full workflow.

Carry the confirmed research blueprint into writing. Do not repeat research intake or reset its round limit. When AI will draft or substantially revise research writing, use the author-guided workflow in the writing plugin ([author-guided-ai-writing.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/scientific-writing/references/author-guided-ai-writing.md)) to retain author control of the scientific story before drafting and at the revision decision gate. It interviews the author in rounds before drafting, keeps an author decision record, and drafts one unit at a time from that record, without treating style as evidence of authorship.

For a plain-language request to improve a manuscript, proposal, report, or
review, first read [manuscript-intake-and-defaults.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/scientific-writing/references/manuscript-intake-and-defaults.md)
in the writing plugin. Follow its mode selection. For audits, report findings only. For proofreading or a specified correction, leave unrelated text intact. Transfer the approved purpose, decision owner, definitions, units, sources, exclusions, output columns, author preference and remaining research interview rounds. Never reopen settled choices. For evidence support, select the writing suite's own claim-source-verification. Keep unresolved scientific issues visible.

For explicit formal screening of supplied records, specialist figure checks, bilingual editing or experiment tracking, consult [companion routing](references/companion-skills.md). Use a reviewed local entry only under its opt-in rules.

## Core Workflow

1. Define the engineering decision or research question.
   - Identify the system, geometry, materials or fluid, operating regime, boundary and initial conditions, outputs, constraints, and intended user.
   - Ask only for missing information that materially changes scientific validity or the work path. State bounded assumptions only for routine choices within the agreed design.

2. Classify the evidence before interpreting it.
   - Label important inputs and results as measured, reported, simulated, derived, assumed, inferred, illustrative, screening-level, proposed, or independently validated.
   - Preserve source identity, applicability, uncertainty, and limitations. Treat search results and AI summaries as discovery aids, not evidence.

3. Establish the technical invariants.
   - Define symbols, dimensions, units, sign conventions, coordinate frames, time bases, system boundaries, property-evaluation states, and data ordering.
   - Keep these definitions consistent across equations, code, tables, figures, and prose.

4. Select the simplest credible method.
   - Begin with analytical bounds, conservation checks, accepted correlations, or a representative baseline case.
   - Add experiments, CFD, reduced-order modeling, or AI/ML only when they answer the physical question or overcome a stated limitation.

5. Verify in proportion to claim strength and consequence.
   - Check dimensional consistency, limiting cases, conservation, uncertainty, sensitivity, repeatability, numerical convergence, validation, leakage, domain shift, and failure modes as applicable.
   - When a result changes materially, identify whether data, code, assumptions, definitions, or boundaries caused the change before treating it as a physical trend.

6. Produce and verify the actual deliverable.
   - Trace claims, equations, figures, and tables to sources, data, transformations, code, environment, and limitations.
   - Run feasible tests, compile or render documents, inspect visual artifacts, and report exactly what was and was not verified.

## Integrity Gates

- Do not repair a scientific-validity problem only by polishing or weakening prose. Revise the analysis, model, experiment, code, data, or evidence chain when required.
- Do not invent a citation, source detail, engineering input, tool result, uncertainty distribution, or completion state. Preserve an unresolved item explicitly when verification is unavailable.
- Do not treat a reproduced number as verification of what it measures. Check each calibration constant, denominator, and region against the physical object it stands for, using the drawing, raw data, or the operator rather than the manuscript's own description.
- When sources conflict, compare definitions, regimes, methods, dates, and evidence quality. Prefer primary evidence and later accepted user corrections; surface consequential conflicts that remain unresolved.
- When an engineering assumption is uncertain, state it, bracket it with a sensitivity or limiting case when feasible, and explain how it affects the conclusion.
- When a required tool or source is unavailable, use a credible non-destructive alternative if one exists. Otherwise state the blocked verification and the evidence needed to complete it.
- Distinguish local edits, staged changes, commits, pushes, releases, deployments, archives, and independent review.

## Task Router

Read only the references needed for the task.

| Task | Read |
| --- | --- |
| Research brief or trade study | [brief-template.md](references/brief-template.md) |
| Plain-language request to improve a manuscript, proposal, report, or review | `scientific-writing` in the writing plugin ([manuscript-intake-and-defaults.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/scientific-writing/references/manuscript-intake-and-defaults.md)) |
| Request to use, compare, install, or combine external research skill libraries | [companion-skills.md](references/companion-skills.md) |
| End-to-end manuscript, review, proposal, thesis chapter, or major revision | [research-workflow-and-revision.md](references/research-workflow-and-revision.md) |
| AI-assisted manuscript, proposal, report, review, or response; author interview before drafting | `scientific-writing` in the writing plugin ([author-guided-ai-writing.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/scientific-writing/references/author-guided-ai-writing.md), [author-interview-question-bank.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/scientific-writing/references/author-interview-question-bank.md)) |
| Technical analysis, DOE, plotting, or results discussion | [technical-writing-analysis.md](references/technical-writing-analysis.md) |
| Equation explanations, claim-evidence audit, methods completeness, or figure/equation narrative | `research-writing-literature` in the writing plugin ([technical-argument-audit.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/research-writing-literature/references/technical-argument-audit.md)) |
| Reader-focused technical-prose audit | `research-writing-literature` in the writing plugin ([technical-prose-clarity.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/research-writing-literature/references/technical-prose-clarity.md)) |
| Abstract, manuscript, proposal, or reviewer-response editorial pass; claim-preserving academic humanization | `research-writing-literature` in the writing plugin ([anti-formulaic-writing.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/research-writing-literature/references/anti-formulaic-writing.md)) |
| Paper drafting or structural revision | `research-writing-literature` in the writing plugin ([paper-writing-style.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/research-writing-literature/references/paper-writing-style.md)) |
| Review article drafting, revision, or evidence-mapped narrative/scoping review | `scientific-writing` in the writing plugin ([review-article-workflow.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/scientific-writing/references/review-article-workflow.md)) |
| Reviewer response, highlighted manuscript, Overleaf package, or submission audit | `scientific-writing` in the writing plugin ([manuscript-revision-submission.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/scientific-writing/references/manuscript-revision-submission.md)) |
| Literature review or research-gap synthesis | `research-writing-literature` in the writing plugin ([literature-review.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/research-writing-literature/references/literature-review.md)) |
| Citation repair, bibliography audit, or claim verification | `scientific-writing` in the writing plugin ([citation-integrity.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/scientific-writing/references/citation-integrity.md)) |
| Dataset, software, benchmark, or repository-centered review | `scientific-writing` in the writing plugin ([dataset-software-review.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/scientific-writing/references/dataset-software-review.md)) |
| Experiment planning or uncertainty analysis | [experimental-design-and-uncertainty.md](references/experimental-design-and-uncertainty.md) |
| Acoustic emission sensing: hit features, RMS and ASL, timing parameters, acquisition settings, waveform checks, or AE methods figures | [acoustic-emission-sensing.md](references/acoustic-emission-sensing.md) |
| CFD, ROM, surrogate, or ML credibility | [model-verification-and-ml-credibility.md](references/model-verification-and-ml-credibility.md) |
| Material result change or construct redefinition | [result-change-and-construct-audit.md](references/result-change-and-construct-audit.md) |
| Pre-submission technical audit of an experimental, imaging, sensing, or ML-measurement paper | [presubmission-technical-audit.md](references/presubmission-technical-audit.md) |
| Data provenance, benchmark design, research package, or public release | [data-provenance-and-release.md](references/data-provenance-and-release.md) |
| Figure, table, Word, PDF, spreadsheet, or slide QA | [scientific-figure-and-artifact-qa.md](references/scientific-figure-and-artifact-qa.md) |
| Scientific schematic, graphical abstract, facility, workflow, or system diagram | [research-schematic-design](../research-schematic-design/SKILL.md) |
| Thermal-fluid AI/ML workflow | [ai-tools-thermal-fluids.md](references/ai-tools-thermal-fluids.md) |
| Research code, pipeline, notebook, or package | [research-coding.md](references/research-coding.md) |
| Overleaf, VS Code, GitHub, git, or archival toolchain | [research-toolchain.md](references/research-toolchain.md) |
| Federal proposal or technical narrative | `research-proposal-development` in the writing plugin ([proposal-development.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/research-proposal-development/references/proposal-development.md)) |
| Proposal budget, budget justification, or subaward budget | `research-proposal-development` in the writing plugin ([budget-and-justification.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/research-proposal-development/references/budget-and-justification.md)) |
| Research presentation or poster | [presentation-slides.md](references/presentation-slides.md) |
| Mechanical-engineering teaching material | [teaching-mechanical-engineering.md](references/teaching-mechanical-engineering.md) |
| Invention disclosure or commercialization support | [innovation-commercialization.md](references/innovation-commercialization.md) |
| Research-project logo, laboratory or software identity, icon, wordmark, or brand asset pack | [research-logo-and-identity.md](references/research-logo-and-identity.md) |
| Request for NED3 writing preferences | `scientific-writing` in the writing plugin ([ned3-research-style.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/scientific-writing/references/ned3-research-style.md)) |
| Calibrated NED3 manuscript drafting or revision with a private corpus | `scientific-writing` in the writing plugin ([ned3-style-calibration-protocol.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/scientific-writing/references/ned3-style-calibration-protocol.md)) |

For document, PDF, spreadsheet, or presentation files, also use any available format-specific skill for file manipulation and rendering. Keep this skill responsible for engineering validity and scientific interpretation.

Treat requests for Han Hu’s writing preferences as requests for NED3 style. For an explicit NED3 style request or a manuscript authored or supervised by Han Hu, use NED3 writing preferences in the writing plugin (`/scientific-writing:ned3-revise` for an interview, `/scientific-writing:ned3-draft` for a new section, or `/scientific-writing:ned3-polish` for noninteractive editing) and read [ned3-research-style.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/scientific-writing/references/ned3-research-style.md) together with the task-specific paper and figure references even when the request does not explicitly ask for style matching. Apply its noun-first wording and evidence-specific vocabulary rules. Do not use generic interrogative clauses or `record` as a catch-all when a precise scientific object is available. When the user provides or configures a private style-calibration corpus, also read [ned3-style-calibration-protocol.md](https://github.com/hanhuark/scientific-writing-skills/blob/main/skills/scientific-writing/references/ned3-style-calibration-protocol.md), retrieve only genre-matched evidence, and report the evidence status of the exemplars used.

For iterative peer-review work, use `reviewer-author-loop` from the writing plugin as the process scaffold when available. Apply this skill to physics, equations, instrumentation, uncertainty, data reduction, figures, modeling assumptions, and claim support.

## Output Contract

- Lead with the engineering answer, finding, or decision.
- State material assumptions, definitions, units, validity ranges, and evidence class.
- Explain the governing mechanism and compare credible alternatives or bounds.
- Report uncertainty, validation, failure modes, and residual risk at the level needed by the claim.
- Provide traceable artifacts and exact verification results when files or code are involved.
- End with the smallest useful next calculation, experiment, simulation, source check, or author decision.
