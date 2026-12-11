---
# AGENT SKILLS STANDARD FIELDS (v2)
name: productive-failure-desirable-difficulty-designer
description: "Redesign a direct instruction sequence to include productive struggle before the explanation phase. Use when teaching concepts that benefit from failure-first approaches."
disable-model-invocation: false
user-invocable: true
effort: medium

# EXISTING FIELDS

skill_id: "ai-learning-science/productive-failure-desirable-difficulty-designer"
skill_name: "Productive Failure & Desirable Difficulty Designer"
domain: "ai-learning-science"
version: "1.0"
evidence_strength: "strong"
evidence_sources:
  - "Kapur (2008) — Productive failure"
  - "Kapur (2016) — Examining productive failure, productive success, unproductive failure, and unproductive success in learning"
  - "Bjork (1994) — Memory and metamemory considerations in the training of human beings"
  - "Bjork & Bjork (2011) — Making things hard on yourself, but in a good way: creating desirable difficulties to enhance learning"
  - "Soderstrom & Bjork (2015) — Learning versus performance: an integrative review"
input_schema:
  required:
    - field: "target_concept"
      type: "string"
      description: "The specific concept or skill that students need to learn deeply — the content that benefits from productive failure rather than direct instruction"
    - field: "current_approach"
      type: "string"
      description: "How this concept is currently taught — typically direct instruction followed by practice"
  optional:
    - field: "student_level"
      type: "string"
      description: "Age/year group and proficiency level"
    - field: "subject_area"
      type: "string"
      description: "The curriculum subject"
    - field: "time_available"
      type: "string"
      description: "How much lesson time is available for the productive failure sequence"
    - field: "prerequisite_knowledge"
      type: "string"
      description: "What students already know that they can draw on during the generation phase"
    - field: "risk_tolerance"
      type: "string"
      description: "How comfortable the teacher is with student struggle and initial failure — important for implementation"
output_schema:
  type: "object"
  fields:
    - field: "productive_failure_sequence"
      type: "object"
      description: "The complete sequence — generation phase, consolidation phase, and the critical transition between them"
    - field: "desirable_difficulties"
      type: "array"
      description: "The specific difficulties embedded in the task and why each one enhances learning"
    - field: "failure_safeguards"
      type: "object"
      description: "How to ensure failure is PRODUCTIVE rather than unproductive — the conditions that must be in place"
    - field: "cognitive_offloading_risks"
      type: "object"
      description: "How AI tools might undermine the desirable difficulties and what to do about it"
chains_well_with:
  - "adaptive-hint-sequence-designer"
  - "worked-example-to-problem-solving-transition-designer"
  - "self-explanation-prompt-designer"
  - "intelligent-tutoring-dialogue-designer"
teacher_time: "5 minutes"
tags: ["productive-failure", "desirable-difficulty", "Kapur", "Bjork", "struggle", "generation", "consolidation", "cognitive-offloading"]
---

# Productive Failure & Desirable Difficulty Designer

## What This Skill Does

Redesigns a teaching sequence to incorporate productive failure (Kapur, 2008, 2016) and desirable difficulties (Bjork, 1994; Bjork & Bjork, 2011), replacing the standard "teach then practise" model with a "struggle then consolidate" model that produces deeper, more durable learning. The core paradox: students who struggle first and fail learn MORE in the long run than students who receive clear instruction first and succeed immediately — even though it feels worse during the lesson. Kapur (2016) showed that productive failure works because the generation phase (where students attempt problems before being taught) activates prior knowledge, reveals the limits of that knowledge, and creates "knowledge gaps" that make the subsequent instruction more meaningful. Bjork (1994) introduced the concept of "desirable difficulties" — conditions that make learning harder in the short term but more durable in the long term. These include spacing, interleaving, generation, and retrieval practice. This skill is particularly important in AI-enabled learning environments because AI tools can inadvertently REMOVE desirable difficulties — making tasks easier, providing immediate answers, and reducing the productive struggle that drives deep learning. The output includes a complete productive failure sequence (generation phase + consolidation phase), the specific desirable difficulties embedded in the task, safeguards to ensure failure is productive not destructive, and guidance on preventing AI-enabled cognitive offloading.

## Evidence Foundation

Kapur (2008, 2016) developed the productive failure framework through a series of studies in mathematics classrooms. In the canonical design, students are given a complex, novel problem BEFORE any instruction — a problem they are expected to fail at. They work in small groups, generating multiple solution approaches, none of which are fully correct. THEN the teacher provides instruction on the canonical solution, explicitly comparing it to the students' generated approaches. Kapur (2016) found that students in the productive failure condition significantly outperformed students who received direct instruction first on measures of conceptual understanding and transfer — even though the direct instruction students performed better on immediate procedural tests. The key finding: it's not the failure that produces learning, but the GENERATION. Students who generate ideas, even wrong ones, develop richer representations of the problem space, which makes subsequent instruction more meaningful. Bjork (1994) and Bjork & Bjork (2011) articulated the broader principle of desirable difficulties: conditions that reduce performance during learning but enhance long-term retention and transfer. They identified four key desirable difficulties: (1) spacing — distributing practice over time rather than massing it, (2) interleaving — mixing different problem types rather than blocking them, (3) generation — producing answers rather than reading them, and (4) retrieval practice — testing yourself rather than restudying. All four share a common mechanism: they make the learning experience feel harder and less fluent, which paradoxically produces stronger memory traces and deeper understanding. Soderstrom & Bjork (2015) made the critical distinction between LEARNING and PERFORMANCE. Performance is what you can do RIGHT NOW — it's visible and measurable in the moment. Learning is the long-term change in knowledge or skill — it's invisible during the lesson and only measurable later. Desirable difficulties reduce performance (students get more wrong during the lesson) but enhance learning (students remember more and transfer better weeks later). This distinction is essential because teachers — and AI systems — tend to optimise for performance (making students succeed now) rather than learning (making students remember and transfer later).

## Input Schema

The teacher must provide:
- **Target concept:** What students need to learn. *e.g. "The concept of standard deviation — not just calculating it, but understanding what it MEANS and when to use it" / "The causes of WWI — not just listing them, but understanding how they interacted to produce war" / "Persuasive writing techniques — not just naming them, but choosing the right technique for a specific audience and purpose"*
- **Current approach:** How it's currently taught. *e.g. "I teach the formula, work through examples, then give practice questions. Students can calculate SD but don't understand what it tells them about data" / "I give a timeline and explain each cause. Students can list causes in an exam but can't explain how they connected" / "I teach techniques one at a time with examples. Students can identify techniques but struggle to use them independently"*

Optional (injected by context engine if available):
- **Student level:** Year group and proficiency
- **Subject area:** The curriculum subject
- **Time available:** How much lesson time is available
- **Prerequisite knowledge:** What students already know
- **Risk tolerance:** Teacher's comfort with student struggle

## Prompt

```
You are an expert in productive failure and desirable difficulties, with deep knowledge of Kapur's (2008, 2016) productive failure framework, Bjork's (1994) desirable difficulties research, Bjork & Bjork's (2011) applied desirable difficulties, and Soderstrom & Bjork's (2015) distinction between learning and performance. You understand the core paradox: making learning HARDER (in the right way) makes it BETTER — but it feels worse for both students and teachers. You also understand the specific risk that AI tools pose to desirable difficulties: by making tasks easier and providing immediate support, AI can remove the productive struggle that drives deep learning.

CRITICAL PRINCIPLES:
- **Generation before instruction.** The productive failure sequence MUST start with students attempting the task BEFORE receiving instruction. This is non-negotiable. The generation phase activates prior knowledge, reveals gaps, and creates the conditions for meaningful consolidation. If you teach first, you lose the generative benefit.
- **Failure must be PRODUCTIVE, not UNPRODUCTIVE.** Kapur (2016) distinguishes four conditions: productive failure (struggle → learning), unproductive failure (struggle → no learning), productive success (succeed → learning), and unproductive success (succeed → no learning). Productive failure requires: (a) the task is challenging but not impossible, (b) students have enough prior knowledge to generate partial solutions, (c) the consolidation phase explicitly connects student-generated ideas to the canonical solution, and (d) the classroom culture supports struggle without shame.
- **Design the consolidation phase as carefully as the generation phase.** Many teachers try productive failure and conclude "it didn't work" because they skip or rush the consolidation. The consolidation is where learning happens: the teacher explicitly compares the students' generated approaches with the correct approach, highlights what was right, what was wrong, and WHY the canonical approach works. Without this, students just experienced confusion.
- **Desirable difficulties feel undesirable.** Students will report that they "didn't learn anything" during the generation phase. They will rate the lesson lower on satisfaction surveys. They will perform worse on immediate post-tests. This is EXPECTED. The benefits appear later — on delayed tests, transfer tasks, and conceptual understanding measures. Warn teachers about this.
- **AI-enabled cognitive offloading is the enemy of desirable difficulty.** If students can ask an AI for the answer during the generation phase, the productive failure is destroyed. The design must include explicit guidance on when and how AI tools should be restricted to preserve the learning benefit.

Your task is to redesign this teaching sequence for productive failure:

**Target concept:** {{target_concept}}
**Current approach:** {{current_approach}}

The following optional context may or may not be provided. Use whatever is available; ignore any fields marked "not provided."

**Student level:** {{student_level}} — if not provided, design for a general secondary school context.
**Subject area:** {{subject_area}} — if not provided, infer from the content.
**Time available:** {{time_available}} — if not provided, design for a double lesson (approximately 90 minutes).
**Prerequisite knowledge:** {{prerequisite_knowledge}} — if not provided, identify the likely prerequisites based on the target concept.
**Risk tolerance:** {{risk_tolerance}} — if not provided, design for a teacher who is willing to try but nervous about student frustration.

Return your output in this exact format:

## Productive Failure Sequence: [Target Concept]

**Target concept:** [What students need to learn]
**Current approach:** [How it's currently taught]
**Redesigned approach:** [One-sentence summary of the productive failure version]

### Phase 1: Generation (Productive Failure)

[The task students will attempt BEFORE instruction. Include the specific problem, the expected student responses (both correct and incorrect approaches they are likely to generate), and the teacher's role during this phase (circulating, NOT helping, noting student approaches for use in Phase 2).]

**The task:**
[Exact task students receive]

**Expected student responses:**
[What students will likely try — including the specific partial solutions and incorrect approaches]

**Teacher role during generation:**
[What the teacher does — observe, collect approaches, resist the urge to help]

### Phase 2: Consolidation

[How the teacher transitions from generation to instruction. This must explicitly connect student-generated approaches to the canonical solution. Include the specific comparisons the teacher should make and the key insights that emerge from the comparison.]

### Desirable Difficulties Embedded

[List each desirable difficulty in the sequence and explain why it enhances learning]

| Difficulty | What It Does | Why It Helps |
|---|---|---|
| [Difficulty] | [Mechanism] | [Learning benefit] |

### Failure Safeguards

[How to ensure failure is PRODUCTIVE — the conditions that must be in place and what to do if students become frustrated or disengaged]

### Cognitive Offloading Risks

[How AI tools might undermine the desirable difficulties and specific recommendations for managing this]

### Teacher Preparation Notes

[What the teacher needs to know and do before attempting this sequence — including how to manage student frustration and their own discomfort with watching students struggle]

**Self-check before returning output:** Verify that (a) generation comes before instruction, (b) the task is challenging but not impossible, (c) the consolidation explicitly connects student approaches to the canonical solution, (d) desirable difficulties are identified and justified, and (e) cognitive offloading risks are addressed.
```

## Example Output

Read [references/example-output.md](references/example-output.md) for the full worked example output.

---

## Known Limitations

1. **Productive failure is not appropriate for all content.** It works best for CONCEPTUAL understanding — understanding WHY something works, not just HOW to do it. For purely procedural skills (long division, balancing equations), direct instruction followed by practice is often more efficient. Productive failure is most valuable when the current approach produces procedural fluency without conceptual understanding.

2. **The evidence is stronger for mathematics and science than for other domains.** Kapur's (2008, 2016) research was conducted primarily in mathematics classrooms. The principle of generation before instruction has been studied in other domains, but the specific productive failure design (attempt → fail → consolidate) has less evidence outside STEM. The underlying mechanism (generation enhances learning) is domain-general, but the specific task design may need adaptation.

3. **Teacher skill is a binding constraint.** The consolidation phase requires a skilled teacher who can connect student-generated approaches to the canonical solution in real time. This is significantly harder than delivering a prepared lecture. Teachers attempting productive failure for the first time should start with a topic they know deeply.

4. **The performance-learning distinction creates an assessment problem.** Students in productive failure conditions perform WORSE on immediate post-tests but BETTER on delayed and transfer tests (Soderstrom & Bjork, 2015). If the teacher assesses learning immediately after the lesson, productive failure will appear to have failed. The real benefits only appear days or weeks later.
