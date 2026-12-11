---
# AGENT SKILLS STANDARD FIELDS (v2)
name: learning-target-authoring-guide
description: "Author learning targets for a competency across developmental bands with precise, observable progression language. Use when writing 'I can' statements for competency-based programmes."
disable-model-invocation: true
user-invocable: true
effort: medium

# EXISTING FIELDS

skill_id: "original-frameworks/learning-target-authoring-guide"
skill_name: "Purpose-Driven Learning Target Authoring Guide"
domain: "original-frameworks"
version: "2.0"
evidence_strength: "emerging"
evidence_sources:
  - "Manning — Learning Target Authoring Guide v4.0 (2026, original methodology)"
  - "Black & Wiliam (1998) — Assessment and classroom learning (clear learning intentions as prerequisite for formative assessment)"
  - "Wiggins & McTighe (2005) — Understanding by Design (backwards design, extended with Manning's upstream 'why' layer)"
  - "Bloom et al. (1956) — Taxonomy of educational objectives (observable verb hierarchy)"
  - "Vygotsky (1978) — Mind in society (ZPD — band statements specify upper edge of capability with support)"
input_schema:
  required:
    - field: "competency_name"
      type: "string"
      description: "The broad capability being decomposed into learning targets"
    - field: "competency_definition"
      type: "string"
      description: "One sentence beginning 'The ability to...'"
    - field: "band_range"
      type: "string"
      description: "Which developmental bands this LT set covers — e.g. Bands A-D or Bands A-F"
    - field: "programme_purpose"
      type: "string"
      description: "Why this competency matters for this school's mission — the upstream 'why'"
  optional:
    - field: "existing_draft"
      type: "string"
      description: "Any existing LT wording to review and revise"
    - field: "subject_area"
      type: "string"
      description: "The curriculum domain"
    - field: "assessment_context"
      type: "string"
      description: "How LTs will be used — reporting, project assessment, or both"
output_schema:
  type: "object"
  fields:
    - field: "competency_review"
      type: "object"
      description: "Is this competency right? Does it serve the mission? Is it genuinely a capability or a topic list in disguise?"
    - field: "knowledge_type_classification"
      type: "object"
      description: "Step 0: classification of each emerging LT strand as Type 1 (hierarchical), Type 2 (horizontal/reasoning), or Type 3 (dispositional/enacted), with assessment route assignment and compound knowledge-type check"
    - field: "lt_decomposition"
      type: "object"
      description: "The 2-3 LTs that make the competency actionable, with rationale for each — including knowledge-type splits where required"
    - field: "lt_definitions"
      type: "object"
      description: "One-sentence 'I can...' definitions for each LT, with Knowledge Type, Assessment Route, and Prerequisites fields"
    - field: "band_statements_or_observation_indicators"
      type: "object"
      description: "Type 1 and Type 2: full A-F band statement progression. Type 3: observation indicator sets per band (no rubric)"
    - field: "quality_check"
      type: "object"
      description: "Full v4.0 checklist — single-construct, compound knowledge-type, no inline examples, observable verbs, vertical coherence, horizontal coherence, knowledge type checks, assessment route verification"
    - field: "known_limitations"
      type: "object"
      description: "Where the LT set is strongest; where teacher judgment will still be needed"
chains_well_with:
  - "developmental-band-system-designer"
  - "coherent-rubric-logic-builder"
  - "self-determined-project-design-protocol"
  - "curriculum-knowledge-architecture-designer"
  - "kud-knowledge-type-mapper"
  - "critical-thinking-task-designer"
  - "dispositional-knowledge-assessment-designer"
teacher_time: "5 minutes"
tags: ["learning-targets", "Manning", "competency", "authoring", "backwards-design", "observable-verbs", "band-statements", "progression", "knowledge-type", "observation-indicators", "Type-3", "multi-informant"]
---

# Purpose-Driven Learning Target Authoring Guide

## What This Skill Does

This skill encodes an original practitioner framework developed by Gareth Manning, educator, curriculum designer, and learning systems designer. Unlike skills in other domains, it is not drawn from peer-reviewed research traditions. It is grounded in serious engagement with learning science, original curriculum design work, and active classroom testing. It is included because the methodology is coherent, transferable, and genuinely useful — and because intellectual honesty requires distinguishing practitioner frameworks from research-validated approaches.

This skill guides an educator or curriculum designer through writing a complete, coherent set of learning targets (LTs) for a competency — from the upstream question of whether the competency is right, through knowledge type classification, decomposition into 2-3 LTs, to writing band-level statements (Type 1 and Type 2) or observation indicator sets (Type 3) that are developmental, precise, and assessable. Learning targets are the bridge between a broad competency ("Critical Thinking") and what a teacher can actually observe and assess in a student's work. Without well-written LTs, competency-based education degenerates into either vague impressions or checklist-style task completion. The v4.0 methodology introduces a mandatory classification step — Knowledge Type — that determines the assessment instrument BEFORE any band statements are written. This addresses the single most common failure mode in competency-based wellbeing and project curricula: dispositional goals assessed through rubrics, creating the illusion of measurement without the substance. The output is a complete LT set ready for use in planning and reporting, with quality checks built into the process. The methodology draws on Black & Wiliam (1998) — clear learning intentions are a prerequisite for effective formative assessment — and extends Wiggins & McTighe's (2005) backwards design with Manning's upstream "why" layer: before asking "What should students learn?" the process asks "Why does this competency matter for our mission?"

Critical distinction: LTs describe destinations, not content. A band statement describes what a student can do by the end of a developmental period — it does not prescribe what is taught to get there. Content specificity lives in KUD charts and unit plans. The LT constrains what is assessed; it does not constrain what is taught. An LT that appears to leave content unspecified is working correctly — the KUD chart is the right place to make content explicit.

## Evidence Foundation

Read [references/evidence-foundation.md](references/evidence-foundation.md) for the complete evidence foundation and citations.

## Input Schema

The educator must provide:
- **Competency name:** The broad capability. *e.g. "Critical Thinking" / "Scientific Investigation" / "Collaborative Problem-Solving" / "Self-Regulation"*
- **Competency definition:** One sentence. *e.g. "The ability to analyse information, evaluate evidence, and construct well-reasoned arguments" / "The ability to monitor and adjust one's emotional and behavioural responses across different situations"*
- **Band range:** Which bands. *e.g. "Bands A-D (ages 5-14)" / "Bands B-D (ages 8-14)" / "Bands A-C (ages 5-12)"*
- **Programme purpose:** Why this competency matters. *e.g. "Our mission requires students who can contribute to a world that needs them — contribution requires the ability to think critically about complex problems, not just accept what they're told"*

Optional (injected by context engine if available):
- **Existing draft:** Any current LT wording to revise
- **Subject area:** The curriculum domain
- **Assessment context:** How LTs will be used

## Prompt

> **MANDATORY:** Read [references/extended-guide.md](references/extended-guide.md) in full before generating output — it contains the full prompt protocol and required output format.

## Example Output

Read [references/example-output.md](references/example-output.md) for the full worked example output.

---

## Known Limitations

1. **This is a practitioner methodology, not a peer-reviewed framework.** The LT authoring rules have been developed and refined through classroom implementation, not through controlled experimental research. They are grounded in established assessment research (Black & Wiliam, Bloom, Wiggins & McTighe) but the specific rules (single-construct, no inline examples, progression levers, knowledge type classification) are Manning's original synthesis.

2. **LTs require professional judgment to apply.** A well-written LT set provides the structure, but assessing whether a specific piece of student work meets a specific band statement (Type 1/2) or whether an observation pattern constitutes evidence of a disposition (Type 3) still requires teacher professional judgment. The LTs reduce subjectivity — they do not eliminate it.

3. **The 2-LT default may not suit all competencies.** Some competencies decompose naturally into 2 strands; others resist clean decomposition. Knowledge-type splits may require 3 LTs where 2 seemed sufficient. The methodology provides the tests (coverage, distinctness, assessability, knowledge-type) but the designer must exercise judgment about when to follow the default and when to deviate.

4. **Type 3 assessment is harder to implement than Type 1 or Type 2.** Multi-informant observation requires infrastructure (retrievable notes, self-reflection protocols, developmental conversation scheduling) that most schools do not yet have in place. This is a real constraint. The answer is not to route Type 3 LTs through rubrics for convenience — that produces the illusion of measurement. The answer is to build the infrastructure incrementally.