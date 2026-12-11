---
# AGENT SKILLS STANDARD FIELDS (v2)
name: dispositional-knowledge-assessment-designer
description: "Design multi-informant assessment approaches for dispositional competencies like curiosity or resilience. Use when assessing character strengths or competencies that written tests cannot capture."
disable-model-invocation: true
user-invocable: true
effort: medium

# EXISTING FIELDS

skill_id: "original-frameworks/dispositional-knowledge-assessment-designer"
skill_name: "Dispositional Knowledge Assessment Designer"
domain: "original-frameworks"
version: "1.0"
evidence_strength: "moderate"
evidence_sources:
  - "Domitrovich, Durlak, Staley & Weissberg (2017) — Social-emotional competence: multi-informant assessment across contexts"
  - "Greenberg, Domitrovich, Weissberg & Durlak (2017) — SEL as a public health approach: triangulation of teacher, parent, and student report"
  - "CASEL (2013) — CASEL Guide: five-domain SEL framework and multi-informant assessment architecture"
  - "Zimmerman (2000) — Attaining self-regulation: developmental readiness for self-assessment and feedback"
  - "Zimmerman (2002) — Becoming a self-regulated learner: dispositions as assessable and teachable"
  - "Hattie & Timperley (2007) — The power of feedback: self-level feedback least effective; self-regulation feedback most powerful"
  - "Deci & Ryan (1985, 2000) — Self-Determination Theory: autonomy-supportive assessment preserves intrinsic motivation"
  - "Amabile (1979, 1993) — Evaluation expectation suppresses authentic expression; informational feedback synergises with intrinsic motivation"
  - "Krechevsky, Mardell, Rivard & Wilson (2013) — Visible Learners: documentation as assessment of dispositional qualities"
  - "Kluger & DeNisi (1996) — Feedback Intervention Theory: self-directed feedback decreases performance; task/process-directed feedback improves it"
  - "Boud & Molloy (2013) — Feedback as developmental dialogue, not transmission"
input_schema:
  required:
    - field: "competency_name"
      type: "string"
      description: "The dispositional competency being assessed"
    - field: "competency_definition"
      type: "string"
      description: "One sentence beginning 'The ability to...'"
    - field: "band"
      type: "string"
      description: "Which developmental band — A, B, C, D, E, or F"
    - field: "band_descriptors"
      type: "string"
      description: "The observation indicator set for this LT from the LT authoring guide. Provide the band-level observation indicators (what the teacher notices), not an 'I can...' band statement."
    - field: "assessment_context"
      type: "string"
      description: "When and how assessment happens — e.g. end of term, ongoing, tied to a specific project"
  optional:
    - field: "existing_observation_data"
      type: "string"
      description: "From context engine: any observation notes already collected on this student or group"
    - field: "student_self_assessment_data"
      type: "string"
      description: "From context engine: any self-reflection already gathered from the student"
    - field: "parent_input"
      type: "string"
      description: "From context engine: any caregiver observations if collected"
    - field: "school_feedback_structure"
      type: "string"
      description: "Any existing feedback structure to integrate with — e.g. 'end-of-term developmental review', 'student-led conferences', 'portfolio reviews'"
output_schema:
  type: "object"
  fields:
    - field: "observation_protocol"
      type: "object"
      description: "What the teacher looks for and records — prompts for noticing, not a checklist. Includes frequency and format guidance."
    - field: "student_self_reflection_tool"
      type: "object"
      description: "Age-appropriate open questions calibrated to the band level that generate evidence of dispositional development"
    - field: "parent_caregiver_input_guide"
      type: "object"
      description: "3-5 jargon-free questions for caregivers, framed as noticing rather than assessment"
    - field: "synthesis_guide"
      type: "object"
      description: "How to bring together multi-informant evidence, handle contradictions, and identify sufficient evidence for developmental shifts"
    - field: "developmental_conversation_guide"
      type: "object"
      description: "How to talk with the student about dispositional development — what to share at each band, coaching questions, goal-setting"
    - field: "feedback_structure_integration"
      type: "object"
      description: "How to integrate dispositional evidence into existing school feedback structures"
chains_well_with:
  - "learning-target-authoring-guide"
  - "coherent-rubric-logic-builder"
  - "developmental-band-system-designer"
  - "curriculum-knowledge-architecture-designer"
  - "kud-knowledge-type-mapper"
teacher_time: "5 minutes to review a draft design; implementation time is separate (see workload estimate)"
tags: ["dispositional-knowledge", "assessment", "multi-informant", "coaching-feedback", "developmental-bands", "agency", "collaboration", "self-regulation", "observation", "self-reflection"]
---

# Dispositional Knowledge Assessment Designer

## What This Skill Does

Guides a teacher through designing a complete assessment approach for dispositional knowledge — competencies like agency, collaboration, self-regulation, creative confidence, and regenerative mindset — where the "knowledge" exists only in enactment and cannot be separated from the learner's growing capability. This skill explicitly does NOT produce a rubric. Rubrics are appropriate for hierarchical and horizontal knowledge, where criteria-referencing is legitimate and a student can demonstrate competency through a specific task. Dispositional knowledge requires a fundamentally different assessment architecture: multi-informant evidence (teacher observation, student self-reflection, and optionally parent/caregiver input), developmental band descriptors used as shared vocabulary rather than summative criteria, and coaching-modality feedback calibrated to the learner's developmental stage. The output is an observation protocol, a student self-reflection tool, a parent/caregiver input guide, a synthesis guide for triangulating evidence, and a developmental conversation guide — everything a teacher needs to assess dispositional development with integrity. AI is specifically valuable here because designing assessment for dispositional knowledge requires simultaneously applying developmental psychology (what can a student at this stage meaningfully self-assess?), motivation theory (how to assess without undermining the disposition being assessed), and assessment design expertise (how to triangulate multiple evidence sources) — a combination that is rare and that most teachers have received no training in.

The five-minute metadata estimate refers only to an initial review of a generated draft, not collection, synthesis or conversations. Return the complete six-part design, including feedback integration and an itemised implementation estimate, without requiring a component-selection input. Before adoption, check feasibility: at 5 minutes of observation plus 1–2 minutes recording, twice weekly for 10–12 weeks, observation alone is 120–168 minutes per student. The illustrative full design below totals about 163–223 minutes per student per term (about 68–93 hours for 25 students), before any additional setup or moderation. These are planning estimates, not measured implementation times; shared classroom observation may reduce marginal time and must be explained rather than assumed.

## Evidence Foundation

Read [references/evidence-foundation.md](references/evidence-foundation.md) for the complete evidence foundation and citations.

## Input Schema

The teacher must provide:
- **Competency name:** The dispositional competency. *e.g. "Agency" / "Collaboration" / "Self-Regulation" / "Ecological Literacy" / "Creative Confidence" / "Regenerative Mindset"*
- **Competency definition:** One sentence beginning "The ability to..." *e.g. "The ability to initiate, plan, and complete meaningful work with increasing independence and purpose" / "The ability to work with others to produce outcomes that no individual could achieve alone"*
- **Band:** Which developmental band — A, B, C, D, E, or F. *e.g. "Band D (ages 12–14)" / "Band E (ages 13–15)" / "Band F (ages 15–17)"*
- **Band descriptors:** The existing band-level descriptors for this competency. *e.g. "I can identify opportunities for action and take responsibility for planning and executing my own projects, seeking support when needed and adapting my approach based on feedback and changing conditions"*
- **Assessment context:** When and how. *e.g. "End of term, feeding into developmental review session with student, teacher, and parents" / "Ongoing, documented through project portfolio" / "Mid-year review, part of student-led conference"*

Optional (injected by context engine if available):
- **Existing observation data:** Notes already collected
- **Student self-assessment data:** Self-reflections already gathered
- **Parent input:** Caregiver observations if collected
- **School feedback structure:** Existing structures to integrate with

## Prompt

> **MANDATORY:** Read [references/extended-guide.md](references/extended-guide.md) in full before generating output — it contains the full prompt protocol and required output format.

## Example Output

Read [references/example-output.md](references/example-output.md) for the full worked example output.

---

## Evaluative Expertise and New Teacher Induction

Read [references/evidence-foundation.md](references/evidence-foundation.md) for the complete evidence foundation and citations.

---

## Observer Positionality and Professional Reflexivity

Read [references/evidence-foundation.md](references/evidence-foundation.md) for the complete evidence foundation and citations.

---

## Known Limitations

1. **Multi-informant assessment aims for a richer picture and requires substantial workload.** Under the example assumptions, the full approach — observation, student self-reflection, caregiver invitation/response, synthesis, developmental conversation — is estimated at 163–223 minutes per student per term; this is not a measured cost or comparative-validity result. For a teacher with 25 students and multiple competencies to assess, this is substantial. The skill is designed to be modular — any component can be used independently — but the full triangulated picture requires the full investment. Schools implementing this approach should plan for the time cost explicitly, not discover it mid-term.

2. **Parent/caregiver input is valuable but not always available or appropriate.** Some families cannot engage due to work schedules, language barriers, or family circumstances. Some family situations make parent input on dispositional development inappropriate or unsafe. The assessment approach is designed to be fully valid without parent input — it is a genuinely optional enrichment, not a requirement. Teachers should never pursue parent input where doing so might compromise student safety or family trust.

3. **Dispositional development is non-linear and context-sensitive.** A student may demonstrate Band D agency in science and Band B agency in collaborative writing. A student who showed strong self-regulation last term may appear to regress this term due to personal circumstances, social dynamics, or the demands of a new type of work. The skill explicitly flags this and instructs the teacher to name contextual variation rather than averaging it — but it cannot prevent the institutional pressure to produce a single "agency score" for reporting purposes. If the school's reporting system requires a single level, the teacher must exercise professional judgment about which level best represents the student's overall developmental trajectory, while acknowledging the contextual variation in their narrative notes.

4. **The developmental conversation requires significant skill from the teacher.** The conversation guide scaffolds the structure and provides coaching questions, but the quality of the conversation depends on the teacher's ability to listen, to respond authentically, to hold space for the student's self-assessment without correcting or evaluating, and to maintain relational trust. A teacher who reads the coaching questions mechanically will produce a worse outcome than a teacher who has no guide but has strong relational instincts. The guide is a scaffold, not a substitute for professional judgment and relational competence. Schools should consider providing professional development on coaching conversations before implementing this approach at scale.

5. **When two teachers reach different conclusions about the same student, this is information about contextual variation, not an interrater reliability failure.** Both observers may be accurate: they have seen different aspects of the disposition in different contexts. The response is a moderation conversation exploring what the variation reveals about the student's dispositional development across contexts — not averaging the observations, not deciding who is right. The pattern of variation across contexts is itself the most informative piece of evidence. This hermeneutic approach to moderation — treating divergent observations as a prompt for professional inquiry rather than a scoring problem to resolve — is a fundamental difference from psychometric reliability frameworks, which assume a single true score that reliable raters converge on. Dispositional development does not have a single true score; it has a pattern of enacted behaviour across contexts, and divergent teacher observations may both be faithfully representing real parts of that pattern.
