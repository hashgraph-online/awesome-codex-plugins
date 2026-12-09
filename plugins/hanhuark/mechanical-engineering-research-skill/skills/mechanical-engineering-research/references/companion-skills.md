# Companion Skill Routing

Use the mechanical-engineering-research skill as the domain-judgment layer.
An external skill library is optional and should add one distinct capability;
it must not replace engineering judgment, source checking, or author
responsibility.

Before installing a third-party skill, read its current documentation, license,
dependencies, and security guidance. Do not give an external tool unpublished
data, proposals, student records, credentials, or sponsor-restricted material
without checking its behavior and the applicable data rights.

## Routing

1. Frame the engineering question, evidence map, assumptions, and final claim
   audit here.
2. Add at most one external library for a missing specialist capability.
3. Keep units, system boundaries, validity ranges, uncertainty, correlation
   and CFD applicability, mechanism explanation, and reader-first technical
   writing under this skill's review.
4. Treat companion output as a draft, lead, tool result, or proposed workflow
   until verified against the sources, data, and actual engineering problem.

| Library | Good fit | Boundary |
| --- | --- | --- |
| [K-Dense Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills) | Package-specific scientific computing, research databases, and a method absent from this suite | Does not establish thermal-fluid validity or source support |
| [Academic Research Skills](https://github.com/imbad0202/academic-research-skills) | Human-gated workflow scaffold for a substantial paper, review, or revision | The author and this skill retain technical decisions and physical judgment |
| [ARIS](https://github.com/wanshuiyin/auto-claude-code-research-in-sleep) | Bounded, reproducible, long-running execution with independent review | Never use for unattended research, automatic submission, or confidential material |
| [Orchestra AI Research Skills](https://github.com/orchestra-research/AI-research-SKILLs) | AI/ML implementation, evaluation, MLOps, inference, or agent systems | It is an AI/ML research library, not a general mechanical-engineering workflow |
| [Nature Skills](https://github.com/Yuan1z0825/nature-skills) | Discovery of selected multilingual research and communication utilities | Review each selected skill; do not install the collection blindly |

### Common combinations

- **Thermal-fluid paper or proposal:** use Academic Research Skills for process
  scaffolding; use this suite for the claim-evidence map, engineering
  interpretation, literature synthesis, figures, and reader-first revision.
- **AI/ML method for a thermal system:** use Orchestra or K-Dense for
  implementation; apply this suite's data-analysis, model-credibility, and
  thermal-fluid checks before making a physical conclusion.
- **Long-running computational study:** use ARIS only with an explicit
  question, baseline, bounded compute/cost, versioned inputs, checkpoints, and
  human decisions at claim-changing milestones.
- **New package or database:** use K-Dense for its procedure, then record the
  exact version, inputs, transformations, validation, and limitations in the
  research project. A skill description is not evidence that an output is
  correct.

The full public catalog and rationale are in
[docs/COMPANION-SKILLS.md](../../../docs/COMPANION-SKILLS.md) when the complete
plugin repository is available.
