# Mechanical Engineering Research Skills

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md)

**Six AI agent skills for heat transfer, fluid mechanics, and thermal system design.** Use them to design experiments, review CFD, analyze measurements, prepare figures, and check the evidence behind a paper. You define the scientific question, check the results independently, and decide what they support.

[Quick install](#quick-install) · [Try an example](#try-it) · [Choose a skill](#choose-a-skill) · [Technical checks](#what-it-catches) · [Before submission](#before-submission)

## Try it

**A focused question goes straight to analysis.** Try this synthetic example with the [coordinator](skills/mechanical-engineering-research/SKILL.md). You can check it by hand.

> In an image of a frosted plate, 1,000 pixels lie inside the plate boundary. A model misses 60 frost pixels and labels 60 bare pixels as frost. The predicted frost coverage matches the measured coverage exactly. Is the segmentation accurate? Show the calculation.

The two errors cancel in the coverage estimate. The absolute coverage error is |60 − 60| / 1,000 = **0**, yet (60 + 60) / 1,000 = **12% of pixels** have the wrong label. To assess where frost forms, inspect the missed and falsely labeled regions separately. To assess crystal size or count, validate those measurements against individual annotations.

**A broad question starts an interview.** Try the same skill with a less specific request.

> Run an extensive literature review on pool boiling and summarize the key findings in a table.

The first questions should establish what you want to decide, which information each study should contribute, what a row represents, and whether any groups, authors, dates, or publishers deserve priority. The next questions depend on your answers.

If you are designing a test facility, you could use one row per apparatus and a separate column for each item below.

| Category | Information to extract |
| --- | --- |
| Evidence | Study, page or figure, and any supplement or thesis verified to describe the same apparatus |
| Heater | Active dimensions and units, heater type, material, and orientation |
| Operating conditions | Working fluid, pressure, and subcooling or saturation condition |
| Temperature measurement | Sensor type and location, surface temperature estimation method, and reported uncertainty |

A thermocouple identifies the sensor. Extrapolation from embedded measurements describes how surface temperature was estimated. Keeping these in separate columns lets you compare facilities. Mark an unreported value as **Not provided** and distinguish it from an inaccessible source or conflicting descriptions.

The agent asks **up to three rounds**, one batch at a time. It can finish early. It then summarizes the design, incorporates corrections, and waits for **explicit confirmation** before searching or analyzing. Confirmation is separate from the three rounds. If the purpose is still missing, the agent leaves that decision with you. See the [interview guide](skills/mechanical-engineering-research/references/human-directed-research.md) for the full exchange and examples for plots and writing.

## Quick install

Choose one installation method. The [Codex manifest](.codex-plugin/plugin.json) and [Claude Code manifest](.claude-plugin/plugin.json) use the plugin name `thermal-fluid-research-workflow`. The coordinating skill is `mechanical-engineering-research`.

### OpenAI Codex

To try the suite in its own workspace, clone the repository and open the clone in Codex.

```bash
git clone https://github.com/hanhuark/mechanical-engineering-research-skill.git
cd mechanical-engineering-research-skill
```

The repository includes [workspace skills](.agents/skills/) that point to the [full skill folders](skills/). In a Codex session at the repository root, type `$` and select `mechanical-engineering-research`, or name the skill in your request. See [Codex skill discovery](https://developers.openai.com/codex/skills/).

For use in your own research project, use this request in Codex.

```text
Use $skill-installer to install these folders from the main branch of
https://github.com/hanhuark/mechanical-engineering-research-skill
  skills/mechanical-engineering-research
  skills/thermal-fluid-analysis
  skills/research-data-analysis
  skills/research-result-verification
  skills/research-schematic-design
  skills/research-slide-design
Flag existing copies before replacing them. List the skills installed.
```

You can also install a single folder for a focused task. If copying manually, use the complete folders under `skills/` in your project's `.agents/skills/` directory. The thin workspace adapters rely on relative paths within this repository. Avoid duplicate installations and keep local edits when updating.

### Claude Code

After cloning, run this from the parent directory of the clone to load the plugin [for one session](https://code.claude.com/docs/en/cli-reference).

```bash
claude --plugin-dir ./mechanical-engineering-research-skill
```

Try `/thermal-fluid-research-workflow:me-cfd-review` with your case description. The [eight workflow prompts](#workflow-prompts) are also readable as plain text.

### Other environments and updates

See the [compatibility guide](docs/HARNESS_COMPATIBILITY.md) for Gemini CLI, Cursor, OpenCode, and GitHub Copilot, the [Antigravity guide](docs/ANTIGRAVITY.md) for local and remote workspaces, and the [MorphMind guide](docs/MORPHMIND.md) for its separate specialist file.

To update a clean clone, run `git pull --ff-only` from its root. Reinstall or refresh any separately copied skills. Check which copy your agent loads and record the revision with `git rev-parse HEAD`. The [changelog](CHANGELOG.md) distinguishes changes on `main` from versioned releases.

## Choose a skill

| Start with | When you need |
| --- | --- |
| [mechanical-engineering-research](skills/mechanical-engineering-research/SKILL.md) | A study plan, literature comparison, cross-disciplinary review, or pre-submission audit |
| [thermal-fluid-analysis](skills/thermal-fluid-analysis/SKILL.md) | Governing balances, correlation limits, experimental uncertainty, CFD credibility, or design tradeoffs |
| [research-data-analysis](skills/research-data-analysis/SKILL.md) | Experimental design, reproducible data reduction, plots, or ML evaluation |
| [research-schematic-design](skills/research-schematic-design/SKILL.md) | Editable apparatus diagrams, mechanism sketches, and graphical abstracts with checked geometry and labels |
| [research-result-verification](skills/research-result-verification/SKILL.md) | Trace reported values to source rows and check calibration, units and affected claims. |
| [research-slide-design](skills/research-slide-design/SKILL.md) | Research talks, posters, slide sequences, and speaker notes |

Start with the coordinator if the task spans several areas. The coordinator and both analysis skills support the research interview. Available tools and data access depend on the host. The skills supply instructions, references, templates, and selected audit scripts. Bring the source material, software, and permissions needed for your task.

### Scientific writing and companion skills

For a student writing interview, start with `$scientific-writing` in interactive revising mode and request **NED3 style**. Bring in `$mechanical-engineering-research` when the argument depends on a physical assumption, measurement definition, recalculation or validation decision. The [writing suite](https://github.com/hanhuark/scientific-writing-skills#optional-author-style) includes a student prompt.

The engineering suite checks what the evidence supports. The separate [Scientific Writing Skills](https://github.com/hanhuark/scientific-writing-skills) plugin provides literature synthesis, manuscript polishing and author-guided revision, proposal development, reviewer responses, and mentoring. Use the confirmed research plan when handing off a writing task. The research interview works without the writing plugin.

Older instructions may refer to *Technical Research Writing Skills*. See the [writing migration guide](https://github.com/hanhuark/scientific-writing-skills/blob/main/docs/MIGRATION.md) for current names. Other optional tools are listed in [Companion Skills](docs/COMPANION-SKILLS.md).

## Human-directed research

Two responsibilities stay with the researcher.

1. **Define the work.** You set the purpose, central concept, and any hypothesis. For exploratory work, the question can be open. You decide whether to adopt a proposed comparison, method, or interpretation.
2. **Judge the result independently.** You should be able to explain the method, identify failure modes, and defend the conclusion. In an unfamiliar field, start with a textbook or primary study and work through an example you can verify. Agreement between AI systems alone cannot establish correctness.

Ask for a way to reproduce each consequential finding. A literature table should point to source pages, a calculation should expose its inputs and units, and a plot should trace back to the data and script. Separate checks actually performed from those still needed. Consider competing explanations before accepting a conclusion.

## Workflow

```mermaid
flowchart TB
    A{"Plan clear?"} -->|Yes| D["Run the agreed task"]
    A -->|No| B["Interview the researcher<br/>Up to three rounds"]
    B --> C{"Plan confirmed?"}
    C -->|Edit| R["Revise summary"]
    R --> C
    C -->|Yes| D
    D --> E["Rigor Gate<br/>Check physics and evidence"]
    E --> F["Researcher reviews findings,<br/>uncertainty and limits"]
    classDef human fill:#e0f2fe,stroke:#0369a1,color:#0c4a6e
    classDef work fill:#ecfdf5,stroke:#047857,color:#064e3b
    class A,C,F human
    class B,R,D,E work
```

[Editable diagram](assets/workflow.mmd) · [Integrated research workflow](skills/mechanical-engineering-research/references/research-workflow-and-revision.md)

## What it catches

| Question | Evidence to examine |
| --- | --- |
| Does a larger Nusselt number justify a better heat sink? | Compare thermal resistance and pressure drop under a stated flow or pumping-power constraint. Check the flow regime, mesh, wall treatment, property model, and validation data. [CFD review example](examples/showcase/cfd-review-memo.md) |
| Does an image measure the intended region? | Match the calibration length to physical surfaces. Distinguish the image crop, physical region, and valid pixels used for each score. [Experimental design and uncertainty](skills/mechanical-engineering-research/references/experimental-design-and-uncertainty.md) |
| Will a model work on a new experiment? | Trace images to runs and compare training, calibration, and evaluation sources. Verify the checkpoint and thresholds. [Model verification](skills/mechanical-engineering-research/references/model-verification-and-ml-credibility.md) |
| Does an acoustic emission plateau indicate a physical limit? | Check per-channel hit timing, dead time, continuous waveforms, and the independent observation used to identify onset. [Acoustic emission sensing](skills/mechanical-engineering-research/references/acoustic-emission-sensing.md) |
| Can a sensor distinguish two physical quantities? | Compare against the controlled variables. Check which observations entered each correlation and whether the quantities have identical ranks. [Analysis checks](skills/mechanical-engineering-research/references/technical-writing-analysis.md#evidence-checks-during-compression) |
| What changes after a calibration correction? | Reproduce the previous calculation, recompute from source data, and track affected figures, thresholds, group membership, and claims. [Result-change audit](skills/mechanical-engineering-research/references/result-change-and-construct-audit.md) |

## Verify results and figures

- “Check a changed calibration against the source rows, captions, panels and text. Keep unrelated wording.”
- “Render the export at its final column width and flag missing labels and small text.”

See [result verification](skills/research-result-verification/SKILL.md) and the [optional export check](skills/research-data-analysis/SKILL.md#verification-before-release). The [local companion reader](skills/mechanical-engineering-research/references/companion-skills.md#optional-local-guidance) supports opt-in guidance for formal screening, figures, bilingual editing and experiment tracking. No external skill is enabled by default.

## Before submission

> Audit this paper against the analysis scripts, source tables, figures, and proposed data release. Identify issues that could change the conclusions first. For each issue, give its location, affected claims, and the evidence needed to resolve it. Leave the manuscript unchanged.

The [pre-submission technical audit](skills/mechanical-engineering-research/references/presubmission-technical-audit.md) starts with geometry, calibration, facility parameters, and energy balance. It then checks derived measurements, timing across instruments, transition and tracking claims, corrections, release consistency, novelty, and submission requirements. Ask for **passed, open, or not applicable** at each step. An unavailable source leaves the associated check open.

Use the [claim–evidence ledger](skills/mechanical-engineering-research/assets/templates/claim-evidence-ledger.csv), [symbols and units ledger](skills/mechanical-engineering-research/assets/templates/symbol-unit-convention-ledger.csv), and [reproducibility manifest](skills/mechanical-engineering-research/assets/templates/reproducibility-manifest.json) as needed. Review [data rights and release guidance](skills/mechanical-engineering-research/references/data-provenance-and-release.md) before sharing material. Use only authorized sources and obtain permission for external uploads or publication.

## Workflow prompts

| Prompt | Use |
| --- | --- |
| [me-experiment-plan](commands/me-experiment-plan.md) | Define controls, measurement locations, uncertainty, and safety checks. |
| [me-correlation-check](commands/me-correlation-check.md) | Check equations, dimensionless groups, and applicability limits. |
| [me-cfd-review](commands/me-cfd-review.md) | Review boundary conditions, convergence, mesh sensitivity, and validation. |
| [me-data-analysis](commands/me-data-analysis.md) | Plan a baseline, data reduction, comparisons, plots, and checks. |
| [me-code-sanity](commands/me-code-sanity.md) | Check units, leakage, and physical plausibility before a larger run. |
| [me-code-review](commands/me-code-review.md) | Review software structure, tests, reproducibility, and release readiness. |
| [me-build-schematic](commands/me-build-schematic.md) | Build editable technical figures and check labels and flow directions. |
| [me-build-slides](commands/me-build-slides.md) | Plan a visual argument and complementary speaker notes. |

## Examples and resources

- **Worked examples** include a [heat exchanger design matrix](examples/showcase/heat-exchanger-design-matrix.md), [boiling literature matrix](examples/showcase/boiling-literature-matrix.md), and [figure discussion](examples/showcase/figure-discussion-before-after.md). See the [showcase](examples/showcase/README.md) for more.
- **Lab adoption** starts with the [quickstart](QUICKSTART.md) and [pilot guide](ADOPTION.md). Additional references cover [teaching](skills/mechanical-engineering-research/references/teaching-mechanical-engineering.md), [research software](skills/mechanical-engineering-research/references/research-coding.md), [innovation](skills/mechanical-engineering-research/references/innovation-commercialization.md), and [research identity](skills/mechanical-engineering-research/references/research-logo-and-identity.md).
- **Related projects** include [BubbleID](https://github.com/cldunlap73/BubbleID), [SeqReg](https://github.com/cldunlap73/SeqReg), [CFDTwin](https://github.com/UARK-NED3/CFDTwin), [DataDroid](https://github.com/spier16/DataDroid-LAM), and [Machine Learning for Engineers](https://github.com/hanhuark/machine-learning-for-engineers).

## Validation

Run `python scripts/check_writing_handoff.py PATH_TO_WRITING_CHECKOUT` against a companion release with result bindings v1. This checks referenced file paths, command basenames and the shared CSV header without executing any companion code. CI pins the reviewed writing commit. Update that pin when changing the supported writing release.

Run these checks from the repository root with Python 3.11, the version used in [CI](.github/workflows/validate.yml).

```bash
python scripts/validate_repo.py
python -m unittest discover -s tests -v
```

CI runs the first command. It checks repository structure, manifests, links, skill adapters, synchronized references, and evaluation fixture structure. The second command exercises the [audit scripts](skills/mechanical-engineering-research/scripts/). The [evaluation scenarios](tests/thermal-fluid-evals/README.md) describe behavior to test in a conversation. Passing repository checks does not establish the validity of an engineering result.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for checks and conventions. Use synthetic examples and exclude unpublished data. Maintainers can consult the [release checklist](RELEASE_CHECKLIST.md), [outreach kit](OUTREACH_KIT.md), and [branding assets](assets/branding/).

## Citation and license

Maintained by [Han Hu](https://github.com/hanhuark) ([LinkedIn](https://www.linkedin.com/in/han-hu-6a0b1630/)). Cite the version or commit used with [CITATION.cff](CITATION.cff). See the [NED³ resource manifest](.ned3/resource-manifest-v0.1.json) for scope and reuse limits. The [MIT license](LICENSE) covers the software. Data rights depend on the source.
