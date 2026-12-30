# Mechanical Engineering Research Skills | Thermal-Fluid Research Workflow

Repository scope, evidence, and reuse boundaries are also available in the
[NED3 resource manifest](.ned3/resource-manifest-v0.1.json).

[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md)

**A writing-first, domain-rigor skill suite for thermal-fluid mechanical engineering research with AI agents.**

[![Version](https://img.shields.io/badge/version-v0.5.0-blue?style=for-the-badge)](CHANGELOG.md)
[![Codex Plugin](https://img.shields.io/badge/Codex-Plugin-blue?style=for-the-badge)](.codex-plugin/plugin.json)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Plugin-purple?style=for-the-badge)](.claude-plugin/plugin.json)
[![Google Antigravity](https://img.shields.io/badge/Google%20Antigravity-Agent%20Skill-4285F4?style=for-the-badge)](docs/ANTIGRAVITY.md)
[![Cursor](https://img.shields.io/badge/Cursor-Agent%20Skill-111111?style=for-the-badge)](docs/HARNESS_COMPATIBILITY.md)
[![OpenCode](https://img.shields.io/badge/OpenCode-Agent%20Skill-4F46E5?style=for-the-badge)](docs/HARNESS_COMPATIBILITY.md)
[![GitHub Copilot](https://img.shields.io/badge/GitHub%20Copilot-Compatible-24292F?style=for-the-badge)](docs/HARNESS_COMPATIBILITY.md)
[![Domain](https://img.shields.io/badge/Domain-Thermal--Fluids-orange?style=for-the-badge)](#what-it-catches)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/hanhuark/mechanical-engineering-research-skill?style=for-the-badge)](https://github.com/hanhuark/mechanical-engineering-research-skill/stargazers)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Follow-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/han-hu-6a0b1630/)

Generic research agents can summarize papers and draft prose. This plugin helps them do the harder mechanical-engineering work: check heat-transfer and fluid-flow assumptions, catch invalid correlation use, question CFD validation, protect uncertainty analysis, explain mechanisms, and turn evidence into decision-ready research artifacts.

Use it when a thermal-fluid answer needs to be physically defensible, not just well written.

The suite keeps task-specific instructions small and discoverable while retaining one coordinator for work that crosses boundaries:

| Skill | Primary use |
|---|---|
| [`mechanical-engineering-research`](skills/mechanical-engineering-research/SKILL.md) | Cross-cutting thermal-fluid research coordination and rigor gates |
| [`thermal-fluid-analysis`](skills/thermal-fluid-analysis/SKILL.md) | Physics, experiments, CFD, correlations, uncertainty, and trade studies |
| [`research-data-analysis`](skills/research-data-analysis/SKILL.md) | Baseline-first DOE, data processing, plots, and ML/CFD/experimental analysis |
| [`research-slide-design`](skills/research-slide-design/SKILL.md) | Graphics-first talks, posters, speaker notes, and visual QA |
| [`research-schematic-design`](skills/research-schematic-design/SKILL.md) | Editable scientific schematics, graphical abstracts, and facility or workflow figures |

The writing skills and writing commands live in the companion [Technical Research Writing Skills](https://github.com/hanhuark/technical-research-writing-skills) plugin: `research-writing-literature`, `research-proposal-development`, `reviewer-author-loop`, `research-mentor-review`, `/me-improve-manuscript`, `/me-author-guided-writing`, `/me-write-section`, `/me-figure-discussion`, `/me-lit-review`, `/me-lit-matrix`, `/me-proposal`, `/me-proposal-aims`, `/reviewer-author-loop`, and the optional Han Hu manuscript mode (`/trw-han-hu-draft`, `/trw-han-hu-revise`). Install both plugins for thermal-fluid writing; they share no skill or command names.

If this helps your research workflow, please star the repo so other mechanical-engineering researchers can find it.

Want the fastest path? Start with [`QUICKSTART.md`](QUICKSTART.md).

| You want to... | Start here |
| --- | --- |
| Try the plugin on one research task | Follow [`QUICKSTART.md`](QUICKSTART.md), then use a prompt you can independently check. |
| Improve a recurring lab workflow | Use the focused-skill pilot table in the [Adoption Guide](ADOPTION.md#research-group-or-mentor-a-small-pilot). |
| Teach the underlying engineering AI practices | Explore the companion [Machine Learning for Engineers](https://github.com/hanhuark/machine-learning-for-engineers) curriculum. |
| Cite or improve the software | Use [CITATION.cff](CITATION.cff) or read [Contributing](#contributing). |

The plugin assists reasoning and workflow; it does not replace the investigator's scientific judgment, source verification, authorship responsibility, or data-rights obligations.

## Companion Skills

This plugin is designed as the thermal-fluid domain layer in a larger research
toolkit. It can pair with specialized external skill libraries for a capability
such as package-specific scientific computing, academic workflow orchestration,
long-running reproducible execution, or AI/ML engineering. It does not bundle
or automatically install third-party skills.

See [Companion Skill Ecosystem](docs/COMPANION-SKILLS.md) for the curated
capability map, practical combinations, and installation, licensing, security,
and confidentiality boundaries. The short version: use an external workflow as
an optional scaffold or implementation guide, and keep this suite responsible
for mechanical meaning, evidence, validity, and final technical claims.

## Writing-First Demo

Most users do not need to name a mode. A plain request is enough:

> Improve the manuscript at C:\Research\Draft\paper.docx using the
> mechanical-engineering-research skill. Make the language professional and
> clear, remove AI-style writing, and check for inconsistencies.

The skill first inspects the document and runs a compact manuscript audit. It
then directly revises safe issues: paragraph flow, terminology, redundant
language, undefined labels, reader clarity, citation placement, and formulaic
AI-style patterns. It preserves equations, numbers, units, figures, citations,
and the document's scientific position.

It does not launch every specialist workflow or begin a long interview by
default. It asks a small set of focused author questions only if the revision
depends on a missing contribution, competing physical explanation, unsupported
claim, unclear figure takeaway, or major story decision. An explicit request to
"interview me" or "grill me" activates the full author-guided decision record.

The typical deliverable is a revised copy, a short audit separating direct
edits from author decisions, and a verification note. Use
`/me-improve-manuscript` from the companion [Technical Research Writing Skills](https://github.com/hanhuark/technical-research-writing-skills)
plugin when a named entrypoint is useful.

## Engineering Claim Review

Paste a prompt like this after installing the skill:

```text
Use the mechanical-engineering-research skill to review this claim:

"The CFD model proves that the new microchannel heat sink is optimal because
the average Nusselt number is 40% higher than the baseline. The simulation used
k-epsilon turbulence, a coarse wall mesh, constant water properties, and three
flow rates between Re = 350 and 900. Pressure drop is not discussed."
```

Expected style of response:

```text
Bottom line: The claim is overconfident. The result may indicate better heat
transfer in the tested cases, but it does not prove optimality.

Key issues:
- Re = 350-900 may be laminar or transitional for the stated geometry, so a
  k-epsilon turbulence model needs justification.
- A coarse wall mesh weakens confidence in wall heat flux and Nusselt number.
- Constant water properties may be acceptable only over a small temperature
  range; the temperature span must be stated.
- A 40% Nusselt increase is incomplete without pressure drop, pumping power,
  and thermal resistance.
- "Optimal" requires a design space, objective function, constraints, and
  uncertainty or grid-independence evidence.

Next checks: compare against laminar correlations or a conjugate heat-transfer
baseline, report y+ or wall treatment, run mesh independence, include pressure
drop and pumping power, and rewrite the claim as evidence from a limited CFD
study rather than proof of global optimality.
```

## Workflow

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "Inter, Segoe UI, Arial, sans-serif", "primaryColor": "#ecfeff", "primaryTextColor": "#0f172a", "primaryBorderColor": "#0f766e", "lineColor": "#475569", "secondaryColor": "#fff7ed", "tertiaryColor": "#f8fafc", "clusterBkg": "#ffffff", "clusterBorder": "#cbd5e1", "edgeLabelBackground": "#ffffff"}}}%%
flowchart TB
    A["Research Request"]:::input
    B["Plugin Router"]:::core

    C["Academic Scaffold"]:::scaffold
    D["ME Judgment Layer"]:::core

    A --> B
    C -. "process" .-> B
    B --> D

    D --> E{"Mode"}:::gate

    E --> F1["Literature Map"]:::lane
    E --> F2["Analysis + DOE"]:::lane
    E --> F3["CFD + Tests"]:::lane
    E --> F4["Writing + Proposals"]:::lane
    E --> F5["Code + AI/ML"]:::lane
    E --> F6["Slides + IP"]:::lane

    F1 --> G
    F2 --> G
    F3 --> G
    F4 --> G
    F5 --> G
    F6 --> G

    G["Rigor Gate"]:::gate
    H["Decision Output"]:::output
    I["Reusable Artifact"]:::artifact

    G --> H --> I

    classDef input fill:#eff6ff,stroke:#2563eb,stroke-width:2px,color:#0f172a;
    classDef core fill:#ccfbf1,stroke:#0f766e,stroke-width:3px,color:#0f172a;
    classDef scaffold fill:#f8fafc,stroke:#64748b,stroke-width:2px,color:#0f172a;
    classDef lane fill:#fff7ed,stroke:#f97316,stroke-width:2px,color:#0f172a;
    classDef gate fill:#fef3c7,stroke:#d97706,stroke-width:3px,color:#0f172a;
    classDef output fill:#ecfdf5,stroke:#16a34a,stroke-width:3px,color:#0f172a;
    classDef artifact fill:#f5f3ff,stroke:#7c3aed,stroke-width:2px,color:#0f172a;
```

Editable Mermaid source: [`assets/workflow.mmd`](assets/workflow.mmd).

## What It Catches

- Correlations used outside their Reynolds, Prandtl, geometry, roughness, orientation, or phase-change validity range.
- CFD claims without mesh independence, wall treatment, convergence, boundary-condition, property-model, or validation evidence.
- Experiment plans missing sensor calibration, uncertainty propagation, repeatability, heat-loss correction, or flow-development checks.
- AI/ML workflows with leakage across videos, surfaces, experiments, geometries, pressures, or simulation families.
- Literature reviews that list papers chronologically instead of synthesizing mechanisms, methods, gaps, and benchmark evidence.
- Proposal sections that describe ambitious methods but do not connect barrier, capability, validation, metrics, risk, and impact.
- Results discussions that report trends without explaining the dominant physics.

## Quick Install

### OpenAI Codex

Ask Codex to install the plugin from GitHub:

```text
Install the Codex plugin from https://github.com/hanhuark/mechanical-engineering-research-skill
```

If your Codex environment does not yet support community plugin installation from a GitHub repo, install the skill folder directly:

```text
Install the Codex skill from GitHub repo hanhuark/mechanical-engineering-research-skill, path skills/mechanical-engineering-research.
```

For a focused task, replace `mechanical-engineering-research` with a folder from the skill-suite table above. Install the full plugin when you want all skills and workflow prompts available together.

Manual install on Windows:

```powershell
git clone https://github.com/hanhuark/mechanical-engineering-research-skill.git
cd mechanical-engineering-research-skill
$skillRoot = "$env:USERPROFILE\.codex\skills"
Copy-Item -Recurse .\skills\mechanical-engineering-research $skillRoot -Force
Copy-Item -Recurse .\skills\thermal-fluid-analysis $skillRoot -Force
Copy-Item -Recurse .\skills\research-data-analysis $skillRoot -Force
Copy-Item -Recurse .\skills\research-slide-design $skillRoot -Force
Copy-Item -Recurse .\skills\research-schematic-design $skillRoot -Force
```

For the writing skills, install [Technical Research Writing Skills](https://github.com/hanhuark/technical-research-writing-skills) the same way.

### Claude Code

Clone this repository and the companion writing plugin, then launch Claude Code with both plugin directories:

```bash
git clone https://github.com/hanhuark/mechanical-engineering-research-skill.git
git clone https://github.com/hanhuark/technical-research-writing-skills.git
claude --plugin-dir ./mechanical-engineering-research-skill --plugin-dir ./technical-research-writing-skills
```

For a persistent install without `--plugin-dir`, for example in the Claude desktop app, clone each repository into `~/.claude/skills/`. Claude Code loads a folder there that contains `.claude-plugin/plugin.json` as a plugin. Update each clone with `git pull --ff-only` and restart Claude Code.

Then invoke one of the workflow prompts, for example:

```text
/thermal-fluid-research-workflow:me-cfd-review
/thermal-fluid-research-workflow:me-correlation-check
/thermal-fluid-research-workflow:me-experiment-plan
/thermal-fluid-research-workflow:me-build-schematic
/technical-research-writing:me-figure-discussion
```

### Google Antigravity

This repository includes a native Antigravity entrypoint at
[`.agents/skills/mechanical-engineering-research/`](.agents/skills/mechanical-engineering-research/).
Clone and open the repository as an Antigravity workspace:

```bash
git clone https://github.com/hanhuark/mechanical-engineering-research-skill.git
cd mechanical-engineering-research-skill
```

Antigravity discovers the skill automatically. Use a thermal-fluid research prompt or invoke it directly with:

```text
/mechanical-engineering-research
```

For an existing project, copy the full canonical suite in [`skills/`](skills/)
to `.agents/skills/`. See
[Google Antigravity installation and remote-session guidance](docs/ANTIGRAVITY.md)
for project, global, and remote installations.

### Gemini CLI

Gemini CLI recognizes the existing neutral Agent Skills adapters under
[.agents/skills](.agents/skills/). Open this repository as a workspace, reload
skills after an update, and select the relevant thermal-fluid skill when the
task requires it. See [Agent Harness Compatibility](docs/HARNESS_COMPATIBILITY.md)
for global installation guidance.

### MorphMind

MorphMind uses uploaded skills attached to individual specialists. Download and
upload the compact [thermal-fluid research specialist](integrations/morphmind/ME_RESEARCH_MORPHMIND_SKILL.md).
See [MorphMind integration guidance](docs/MORPHMIND.md) for setup, authorized
project context, and step-review recommendations.

### Cursor

Open this repository as a Cursor workspace. Cursor discovers the native skill
adapters under [`.cursor/skills/`](.cursor/skills/) in Agent mode. Invoke a
relevant skill from the slash-command menu, or let Cursor select it from your
thermal-fluid research request.

### OpenCode

OpenCode discovers the existing [`.agents/skills/`](.agents/skills/) adapters.
Open this repository as a workspace and explicitly select a skill when useful,
for example `@thermal-fluid-analysis` or `@research-data-analysis`.

### GitHub Copilot

Copilot is compatible through repository instructions and custom agents, rather
than through a separate copy of the skill suite. In a research project that
contains this suite, use a short `.github/copilot-instructions.md` file to
route Copilot to the relevant canonical skill. See
[Agent Harness Compatibility](docs/HARNESS_COMPATIBILITY.md) for a safe
template and installation guidance.

## Use With Generic Academic Workflows

This plugin does not replace broad academic-research tools. Use generic academic workflows for process scaffolding: outline, citation management, drafting sequence, peer-review loop, and finalization. Use this plugin when the work depends on thermal-fluid validity: regimes, assumptions, correlations, property variation, scaling, CFD credibility, experiment design, uncertainty, and engineering tradeoffs.

```text
academic research workflow = process scaffold
mechanical-engineering-research = thermal-fluid domain judgment layer
focused skills = task-specific guidance
```

## Workflow Prompts

| Prompt | Use |
|---|---|
| [`me-correlation-check.md`](commands/me-correlation-check.md) | Check whether equations, correlations, and dimensionless groups are being used within valid limits. |
| [`me-cfd-review.md`](commands/me-cfd-review.md) | Review CFD setup, mesh, wall treatment, convergence, validation, and claim strength. |
| [`me-experiment-plan.md`](commands/me-experiment-plan.md) | Plan thermal-fluid experiments around instrumentation, calibration, uncertainty, repeatability, and safety. |
| [`me-code-sanity.md`](commands/me-code-sanity.md) | Run a fast preflight for units, leakage, baselines, and physics checks. |
| [`me-data-analysis.md`](commands/me-data-analysis.md) | Plan baseline-first thermal-fluid data analysis and hypothesis-driven DOE. |
| [`me-build-slides.md`](commands/me-build-slides.md) | Build graphics-first research presentations and speaker notes. |
| [`me-build-schematic.md`](commands/me-build-schematic.md) | Build editable scientific schematics, graphical abstracts, and facility or workflow figures. |
| [`me-code-review.md`](commands/me-code-review.md) | Perform a full architecture, reproducibility, testing, and release review. |

Writing prompts, including manuscript improvement, author-guided writing, section writing, figure discussion, literature review, proposals, the reviewer-author loop, and Han Hu manuscript mode, are in [Technical Research Writing Skills](https://github.com/hanhuark/technical-research-writing-skills).

## Showcase

The examples are synthetic, public-safe artifacts designed to show the plugin's expected behavior:

| Artifact | What it demonstrates |
|---|---|
| [`cfd-review-memo.md`](examples/showcase/cfd-review-memo.md) | How to downshift overclaimed CFD evidence into a defensible review memo. |
| [`heat-exchanger-design-matrix.md`](examples/showcase/heat-exchanger-design-matrix.md) | How to compare design options by mechanism, pressure drop, manufacturability, and risk. |
| [`boiling-literature-matrix.md`](examples/showcase/boiling-literature-matrix.md) | How to synthesize a boiling literature review by mechanism rather than paper order. |
| [`proposal-aims-rewrite.md`](examples/showcase/proposal-aims-rewrite.md) | How to convert vague proposal aims into reviewer-ready technical aims. |
| [`figure-discussion-before-after.md`](examples/showcase/figure-discussion-before-after.md) | How to rewrite a weak results paragraph into a physical explanation. |

## Capabilities

| Area | What the plugin helps with | Reference |
|---|---|---|
| Skill coordinator | Cross-cutting research routing, evidence classification, and integrity gates | [`SKILL.md`](skills/mechanical-engineering-research/SKILL.md) |
| Thermal-fluid analysis | Physics, experiments, CFD, correlations, uncertainty, and engineering tradeoffs | [`SKILL.md`](skills/thermal-fluid-analysis/SKILL.md) |
| Writing and literature | Research narratives, critical reviews, citations, and figure-led discussion | [`research-writing-literature`](https://github.com/hanhuark/technical-research-writing-skills/blob/main/skills/research-writing-literature/SKILL.md) (writing plugin) |
| Proposal development | Solicitation alignment, reviewer criteria, preliminary evidence, milestones, risks, and figures | [`research-proposal-development`](https://github.com/hanhuark/technical-research-writing-skills/blob/main/skills/research-proposal-development/SKILL.md) (writing plugin) |
| Data analysis | Baseline-first DOE, traceable data work, plots, CFD/experimental analysis, and ML evaluation | [`SKILL.md`](skills/research-data-analysis/SKILL.md) |
| Slide design | Research talks and posters with clean visual logic and complementary speaker notes | [`SKILL.md`](skills/research-slide-design/SKILL.md) |
| Mentor review | Constructive feedback that distinguishes required revisions, recommendations, and author questions | [`research-mentor-review`](https://github.com/hanhuark/technical-research-writing-skills/blob/main/skills/research-mentor-review/SKILL.md) (writing plugin) |
| Reviewer-author loop | Repeated review, revision, verification, re-review, rebuttal planning, and pause decisions | [`reviewer-author-loop`](https://github.com/hanhuark/technical-research-writing-skills/blob/main/skills/reviewer-author-loop/SKILL.md) (writing plugin) |
| Research workflow | Source-aware thermal-fluid research, assumptions, correlations, trade studies, validation | [`SKILL.md`](skills/mechanical-engineering-research/SKILL.md) |
| Literature review | Critical review, seminal-work tracing, citation path, review figures, benchmark tables | [`literature-review.md`](https://github.com/hanhuark/technical-research-writing-skills/blob/main/skills/research-writing-literature/references/literature-review.md) (writing plugin) |
| Citation integrity | Claim-level support, bibliography checks, numeric citation repair | [`citation-integrity.md`](https://github.com/hanhuark/technical-research-writing-skills/blob/main/skills/technical-research-writing/references/citation-integrity.md) (writing plugin) |
| Dataset/software reviews | Multi-channel discovery, maturity labels, benchmark and repository synthesis | [`dataset-software-review.md`](https://github.com/hanhuark/technical-research-writing-skills/blob/main/skills/technical-research-writing/references/dataset-software-review.md) (writing plugin) |
| Paper writing style | Abstracts, methods, figure-led results, conclusions, AI/ML paper style | [`paper-writing-style.md`](https://github.com/hanhuark/technical-research-writing-skills/blob/main/skills/research-writing-literature/references/paper-writing-style.md) (writing plugin) |
| Author-guided AI writing | Author interview, decision record, evidence map, unit-by-unit drafting, and reader-side revision | [`author-guided-ai-writing.md`](https://github.com/hanhuark/technical-research-writing-skills/blob/main/skills/technical-research-writing/references/author-guided-ai-writing.md), [`author-interview-question-bank.md`](https://github.com/hanhuark/technical-research-writing-skills/blob/main/skills/technical-research-writing/references/author-interview-question-bank.md) (writing plugin) |
| Revision and submission | Reviewer responses, highlighted manuscripts, source packages, release audits | [`manuscript-revision-submission.md`](https://github.com/hanhuark/technical-research-writing-skills/blob/main/skills/technical-research-writing/references/manuscript-revision-submission.md) (writing plugin) |
| Technical writing | Methodology detail, modeling assumptions, results discussion | [`technical-writing-analysis.md`](skills/mechanical-engineering-research/references/technical-writing-analysis.md) |
| Experiments and uncertainty | Measurement models, DOE, calibration, synchronization, uncertainty budgets | [`experimental-design-and-uncertainty.md`](skills/mechanical-engineering-research/references/experimental-design-and-uncertainty.md) |
| Acoustic emission sensing | Hit features, RMS and ASL, timing parameters, acquisition settings, waveform checks, AE methods figures, standards | [`acoustic-emission-sensing.md`](skills/mechanical-engineering-research/references/acoustic-emission-sensing.md) |
| Model credibility | CFD verification/validation, ROMs, surrogates, ML generalization | [`model-verification-and-ml-credibility.md`](skills/mechanical-engineering-research/references/model-verification-and-ml-credibility.md) |
| Result-change audit | Construct, boundary, data, code, and assumption root-cause checks | [`result-change-and-construct-audit.md`](skills/mechanical-engineering-research/references/result-change-and-construct-audit.md) |
| Data and release | Provenance, rights, benchmark design, reproducibility, public packages | [`data-provenance-and-release.md`](skills/mechanical-engineering-research/references/data-provenance-and-release.md) |
| Figure and artifact QA | Final-size figures, tables, PDFs, Word, spreadsheets, and slides | [`scientific-figure-and-artifact-qa.md`](skills/mechanical-engineering-research/references/scientific-figure-and-artifact-qa.md) |
| Proposal development | DOE/NSF/NASA-style narratives, solicitation alignment, milestones, risks | [`proposal-development.md`](https://github.com/hanhuark/technical-research-writing-skills/blob/main/skills/research-proposal-development/references/proposal-development.md) (writing plugin) |
| Budget and justification | Sponsor budget rules, institutional workbooks, cost bases, subawards, indirect costs, reconciliation | [`budget-and-justification.md`](https://github.com/hanhuark/technical-research-writing-skills/blob/main/skills/research-proposal-development/references/budget-and-justification.md) (writing plugin) |
| Research coding | Reproducible scripts, notebooks, plotting, simulation automation, code review | [`research-coding.md`](skills/mechanical-engineering-research/references/research-coding.md) |
| Presentations | Graphics-first research talks, slide logic, speaker notes, backup slides | [`presentation-slides.md`](skills/mechanical-engineering-research/references/presentation-slides.md) |
| AI/ML tools | Computer vision, sequence models, sensor fusion, surrogate modeling | [`ai-tools-thermal-fluids.md`](skills/mechanical-engineering-research/references/ai-tools-thermal-fluids.md) |
| Teaching | Engineering-first explanations, derivations, code, and transfer tasks | [`teaching-mechanical-engineering.md`](skills/mechanical-engineering-research/references/teaching-mechanical-engineering.md) |
| Toolchain | Overleaf, VS Code, GitHub, git, releases, reproducibility hygiene | [`research-toolchain.md`](skills/mechanical-engineering-research/references/research-toolchain.md) |
| Innovation | Invention disclosure, patent-support packets, commercialization briefs | [`innovation-commercialization.md`](skills/mechanical-engineering-research/references/innovation-commercialization.md) |

## Validation

Run repository validation:

```powershell
python scripts\validate_repo.py
python -m unittest -v tests.test_skill_scripts
```

Optional local Codex/plugin validation:

```powershell
python "$env:USERPROFILE\.codex\skills\.system\skill-creator\scripts\quick_validate.py" ".\skills\mechanical-engineering-research"
python "$env:USERPROFILE\.codex\skills\.system\plugin-creator\scripts\validate_plugin.py" "."
```

The CI workflow in [`.github/workflows/validate.yml`](.github/workflows/validate.yml) runs the repository validation script and checks the thermal-fluid eval fixtures.

## Release Notes

See [`CHANGELOG.md`](CHANGELOG.md). `v0.5.0` is a breaking release: the writing skills, writing commands, and writing references moved to the companion [Technical Research Writing Skills](https://github.com/hanhuark/technical-research-writing-skills) plugin. The `v0.3.1` release line adds the anti-formulaic editorial pass to the modular suite; `v0.3.0` introduced the focused skills while retaining the original coordinator for existing users.

## Related Tools

| Tool | Use |
|---|---|
| [BubbleID](https://github.com/cldunlap73/BubbleID) | Computer vision for bubble and interface dynamics |
| [SeqReg](https://github.com/cldunlap73/SeqReg) | Sequence regression for boiling and sensor data |
| [CFDTwin](https://github.com/UARK-NED3/CFDTwin) | CFD surrogate modeling and digital-twin workflows |
| [DataDroid-LAM](https://github.com/spier16/DataDroid-LAM) | Lab analysis and automation tooling |
| [MEEG-54403](https://github.com/hanhuark/MEEG-54403) | Machine Learning for Mechanical Engineers course material |

## Contributing

Contributions are welcome when they improve reusable thermal-fluid research practice: stronger validity checks, better examples, clearer workflows, more robust eval fixtures, or better installation documentation. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Maintainer Resources

- [`ADOPTION.md`](ADOPTION.md): bounded individual, lab, and mentor pilots.
- [`OUTREACH_KIT.md`](OUTREACH_KIT.md): factual public-post, researcher-message, and pilot-feedback templates.
- [`RELEASE_CHECKLIST.md`](RELEASE_CHECKLIST.md): release, archival-citation, and communication checks.
- [`assets/branding/`](assets/branding/): reproducible social-preview candidate and generation script.

## Citation

If this plugin informs published research, teaching, or a public research workflow, cite the repository version or commit used. GitHub can export the machine-readable metadata in [`CITATION.cff`](CITATION.cff). A DOI should be added only through a versioned archival release.

## License

MIT License. See [`LICENSE`](LICENSE).
