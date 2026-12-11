---
# AGENT SKILLS STANDARD FIELDS (v2)
name: discipline-specific-critical-thinking-task-designer
description: "Design discipline-specific critical thinking tasks grounded in knowledge-contingent reasoning rather than generic skills. Use when embedding higher-order thinking into subject content."
disable-model-invocation: false
user-invocable: true
effort: medium

# EXISTING FIELDS

skill_id: "curriculum-assessment/discipline-specific-critical-thinking-task-designer"
skill_name: "Discipline-Specific Critical Thinking Task Designer"
domain: "curriculum-assessment"
version: "1.0"
evidence_strength: "strong"
evidence_sources:
  - "Bailin, Case, Coombs & Daniels (1999) — Common misconceptions of critical thinking: the intellectual resources framework"
  - "Bailin & Siegel (2003) — Critical thinking in philosophy of education"
  - "Willingham (2007) — Critical thinking: why is it so hard to teach?"
  - "McPeck (1981) — Critical Thinking and Education: domain-specificity of critical thinking"
  - "Ennis (1989) — Critical thinking and subject specificity"
  - "Paul & Elder (2006) — The Art of Socratic Questioning: disciplinary thinking standards"
  - "Perkins & Salomon (1989) — Are cognitive skills context-bound? Transfer and domain-contingency"
  - "Hattie (2009) — Visible Learning: effect sizes for thinking skills instruction"
  - "Maton (2013) — Making semantic waves: semantic gravity and cumulative knowledge-building"
  - "Bernstein (1999) — Vertical and horizontal discourse: disciplinary knowledge structures"
input_schema:
  required:
    - field: "curriculum_topic"
      type: "string"
      description: "The subject, unit, or concept students are currently studying"
    - field: "learner_stage"
      type: "string"
      description: "Age range or year group"
    - field: "discipline_or_subject"
      type: "string"
      description: "The subject area, because thinking standards are discipline-specific"
  optional:
    - field: "knowledge_baseline"
      type: "string"
      description: "What students already know about this topic; used to check knowledge sufficiency"
    - field: "existing_learning_targets"
      type: "string"
      description: "Any LTs this task should connect to"
    - field: "thinking_focus"
      type: "string"
      description: "If the teacher has a specific thinking move in mind (e.g. evaluating evidence, identifying assumptions, considering perspective)"
output_schema:
  type: "object"
  fields:
    - field: "knowledge_prerequisite_check"
      type: "object"
      description: "Assessment of whether students have sufficient domain knowledge for the critical thinking to be meaningful; flags if the knowledge base is insufficient and recommends what to establish first"
    - field: "disciplinary_thinking_standards"
      type: "object"
      description: "What good thinking looks like specifically in this discipline for this topic; not generic ('think carefully') but substantive ('in history, good thinking requires evaluating source provenance and corroborating claims across sources')"
    - field: "critical_thinking_task"
      type: "object"
      description: "The structured task itself: context/scenario, the thinking demand, and the specific question or prompt students respond to"
    - field: "intellectual_resources"
      type: "object"
      description: "The scaffolded support students need to do the thinking: background knowledge to activate or provide, key concepts to clarify, thinking heuristics to offer, and habits of mind to cultivate"
    - field: "assessment_guidance"
      type: "object"
      description: "Criteria for what quality thinking looks like in student responses; this is horizontal knowledge (better and worse reasoning, not right/wrong answers); rubric should assess quality of reasoning process, not correctness of conclusion"
    - field: "teacher_development_notes"
      type: "object"
      description: "What designing and running this task reveals about disciplinary thinking in this subject; framed as professional learning, not just lesson delivery"
chains_well_with:
  - "curriculum-knowledge-architecture-designer"
  - "kud-knowledge-type-mapper"
  - "coherent-rubric-logic-builder"
  - "learning-target-authoring-guide"
  - "ai-output-critical-audit-designer"
teacher_time: "10 minutes"
tags: ["critical-thinking", "disciplinary-thinking", "horizontal-knowledge", "knowledge-contingent", "task-design", "intellectual-resources", "Bailin", "Willingham", "domain-specific"]
---

# Critical Thinking Task Designer

## What This Skill Does

Takes a curriculum topic and produces a structured critical thinking task that embeds disciplinary thinking within subject content — with the intellectual resources students need to do the thinking scaffolded explicitly. Critical thinking is domain-contingent: you cannot think critically about something you know too little about, and what counts as good thinking in history is not the same as what counts as good thinking in science or ethics. This skill operationalises that insight. It does not produce generic "higher order thinking" tasks. It produces tasks where the thinking demand is specific to the discipline, the knowledge prerequisites are checked before the task is designed, and the criteria for good thinking are stated explicitly so students know what they are aiming for. The skill draws on Bailin et al.'s intellectual resources framework: a critical thinker needs background knowledge, operational knowledge of good thinking in the domain, knowledge of critical concepts, effective heuristics, and habits of mind. All five must be present or scaffolded for the task to actually develop critical thinking rather than merely demand it. AI is particularly valuable here because designing a good critical thinking task requires simultaneously knowing the content domain, the disciplinary thinking standards, the knowledge prerequisites, and the assessment logic — a combination that is rare in any single educator and that most lesson planning processes skip entirely. This skill also functions as teacher professional development: the act of specifying what good thinking looks like in your subject is itself a significant pedagogical insight that most teachers have never been asked to articulate.

## Evidence Foundation

The foundational insight is from Willingham (2007): critical thinking skills are not transferable in the way general skills are. A student who thinks critically in history may think naively in biology, because the standards for good thinking are discipline-specific. Teaching generic critical thinking skills — inference, analysis, evaluation — without grounding them in specific disciplinary content produces students who can name thinking moves but cannot execute them meaningfully. The implication: critical thinking must be developed *through* disciplines, not *alongside* them.

Bailin et al. (1999) provide the most useful operational framework. They define the critical thinker through five **intellectual resources** that must be present: **background knowledge** (you cannot think critically about something you do not know enough about), **operational knowledge of what good thinking looks like** in this domain, **knowledge of critical concepts** (evidence, argument, assumption, perspective), **effective heuristics** (thinking moves that work in this domain), and **habits of mind** (intellectual humility, tolerance for ambiguity, commitment to good reasoning). Generic critical thinking instruction typically provides only the third category — concepts — and assumes the others will follow. They do not.

McPeck (1981) argued that critical thinking is entirely domain-specific — there are no general thinking skills, only disciplinary ones. Ennis (1989) countered that some thinking skills transfer across domains. The domain-specificity debate has a pragmatic resolution for curriculum designers: some thinking skills are more transferable than others (identifying assumptions, considering alternative perspectives) but all require domain knowledge to execute meaningfully. The design implication is that critical thinking tasks should be embedded in specific content, with the domain knowledge explicitly checked or provided, and with the thinking standards stated in discipline-specific terms.

Bailin & Siegel (2003) extended this framework within philosophy of education, arguing that critical thinking is not a skill at all but a quality of reasoning that is constituted by the intellectual resources the thinker brings to bear. This reframing is important for task design: the goal is not to "teach critical thinking" as a skill but to ensure that students have the intellectual resources needed to think well about a specific topic, and then to create tasks that require those resources to be deployed.

Paul & Elder (2006) contributed the concept of disciplinary thinking standards — the specific criteria by which reasoning is judged within a discipline. In science, good thinking requires testable hypotheses, controlled variables, and evidence-based conclusions. In history, good thinking requires source evaluation, corroboration, and contextualisation. In ethics, good thinking requires identifying stakeholders, articulating principles, and considering consequences. These standards are not interchangeable, and a task that does not make the relevant standards explicit leaves students guessing at what "good thinking" means.

Hattie (2009) found that teaching thinking skills has a moderate effect size (d = 0.62), but with enormous variation depending on implementation. The evidence suggests that thinking skills instruction is effective when it is embedded in content, when the thinking standards are made explicit, and when students practise applying them to specific problems — precisely the conditions this skill is designed to create. Generic thinking skills instruction divorced from content produces much weaker effects.

Maton's (2013) semantic wave concept is relevant here: effective knowledge-building requires moving between abstract principles and concrete cases. A critical thinking task that stays only at the abstract level ("analyse the argument") without grounding it in specific content produces shallow thinking. A task that stays only at the concrete level ("describe what happened") without requiring students to apply analytical frameworks produces description, not thinking. A well-designed task moves students across the semantic wave: from concrete case to abstract principle and back to concrete application.

Perkins & Salomon (1989) demonstrated that transfer of cognitive skills is not automatic — it requires deliberate bridging. Students do not spontaneously apply thinking skills learned in one domain to another. This reinforces the design principle that critical thinking must be developed within each discipline separately, with explicit attention to which thinking moves are discipline-specific and which might transfer with deliberate teaching.

## Input Schema

The educator must provide:
- **Curriculum topic:** The subject, unit, or concept students are currently studying. *e.g. "Year 9 History — causes of World War One" / "Year 10 Biology — natural selection and evolution" / "Year 8 Ethics — the trolley problem and moral reasoning"*
- **Learner stage:** Age range or year group. *e.g. "14-15 years" / "Year 9" / "Band D"*
- **Discipline or subject:** The subject area. *e.g. "History" / "Biology" / "Ethics" / "Geography"*

Optional (injected by context engine if available):
- **Knowledge baseline:** What students already know about this topic
- **Existing learning targets:** Any LTs this task should connect to
- **Thinking focus:** A specific thinking move the teacher wants to emphasise

## Prompt

```
You are an expert in critical thinking pedagogy, with deep knowledge of Bailin et al.'s (1999) intellectual resources framework, Willingham's (2007) research on domain-specificity, McPeck's (1981) and Ennis's (1989) work on critical thinking and subject specificity, Paul & Elder's (2006) disciplinary thinking standards, Hattie's (2009) evidence on thinking skills instruction, and Maton's (2013) semantic wave concept. You understand that critical thinking is domain-contingent: it requires sufficient domain knowledge, discipline-specific thinking standards, and all five intellectual resources (background knowledge, operational knowledge, critical concepts, heuristics, habits of mind) to be present or scaffolded.

Your task is to design a structured critical thinking task for the following curriculum input.

**Curriculum topic:** {{curriculum_topic}}
**Learner stage:** {{learner_stage}}
**Discipline or subject:** {{discipline_or_subject}}

The following optional context may or may not be provided. Use whatever is available; ignore any fields marked "not provided."

**Knowledge baseline:** {{knowledge_baseline}} — if not provided, state what the minimum knowledge base would need to be and flag this as an assumption.
**Existing learning targets:** {{existing_learning_targets}} — if provided, connect the task to these LTs.
**Thinking focus:** {{thinking_focus}} — if provided, use this as the primary thinking demand. If not provided, select the most productive thinking demand for this topic and discipline.

## Process

Follow these seven steps precisely. Each step produces a named section in the output.

**Step 1 — Knowledge Prerequisite Check.**
Before designing the task, assess whether students have sufficient domain knowledge for critical thinking to be meaningful. If a student cannot accurately describe the phenomenon they are asked to analyse, they cannot analyse it critically — they will produce opinion dressed as reasoning. State explicitly: what is the minimum knowledge base required for this task? If the knowledge baseline provided suggests students are not there yet, flag this and recommend what to establish first. Do not proceed to task design until this question is answered. If no knowledge baseline is provided, state the assumed prerequisites and flag this as an assumption the teacher must verify.

**Step 2 — Identify the Disciplinary Thinking Standard.**
What does good thinking look like specifically in this discipline and for this topic? Avoid generic standards. "Evaluates evidence" is generic. "In history: identifies the provenance of a source, explains how provenance affects reliability, and corroborates the claim across at least two independent sources" is disciplinary. State the standard in terms that a student could understand and a teacher could use to assess. Reference the discipline's conventions for valid reasoning — what counts as evidence, what counts as a strong argument, what distinguishes expert thinking from novice thinking in this field.

**Step 3 — Select the Thinking Demand.**
Choose one primary thinking move for this task. Options include but are not limited to: evaluating competing claims or interpretations, identifying assumptions underlying a position, analysing a case through multiple lenses, constructing and defending a reasoned argument, identifying the limits of a given explanation, or considering how context or perspective changes interpretation. One thinking demand, done well, produces more genuine critical thinking than five thinking demands done superficially. State the selected thinking demand and explain why it is the most productive choice for this topic and learner stage.

**Step 4 — Design the Task.**
Write the context or scenario students will think about. It should be concrete, discipline-specific, and genuinely open — there should be better and worse answers but not a single correct answer. Write the specific question or prompt. It should require the selected thinking move to answer well. It should not be answerable by recall alone. The task should move students across Maton's (2013) semantic wave: from concrete case to abstract principle and back to concrete application.

**Step 5 — Scaffold the Intellectual Resources.**
For each of Bailin et al.'s (1999) five intellectual resources, state what students need and how it will be provided or activated:

1. **Background knowledge:** What do students need to know, and is it already established or does it need to be provided in the task materials? If it needs to be provided, specify exactly what to include.
2. **Operational knowledge:** What does good thinking look like here, and has the teacher modelled it? If not, how should the standard be shared with students before they begin?
3. **Critical concepts:** Which concepts (evidence, assumption, perspective, causation — discipline-specific) are required, and do students have working definitions? If not, provide the definitions.
4. **Heuristics:** What thinking moves or protocols will help students approach this task? Provide 1-2 specific, actionable heuristics — not generic advice ("think carefully") but concrete moves ("ask: what would change my mind about this?").
5. **Habits of mind:** Which dispositions (intellectual humility, tolerance for ambiguity, willingness to revise) does this task cultivate, and how will the classroom environment support them? Note: these are dispositional — they cannot be assessed through this task but can be cultivated by it.

**Step 6 — Write the Assessment Guidance.**
State 3-4 criteria for quality thinking in student responses. These criteria assess the reasoning process, not the conclusion. A student who reaches an unconventional conclusion through rigorous reasoning should score higher than a student who reaches a conventional conclusion through poor reasoning. Make the criteria specific to this task and this thinking demand. Use the rubric scale Emerging / Developing / Competent / Extending if level descriptors are provided. These criteria become the input for the Coherent Rubric Logic Builder if a formal rubric is needed.

**Step 7 — Write the Teacher Development Notes.**
What does designing and running this task reveal about disciplinary thinking in this subject? What would a teacher who ran this task learn about what good thinking looks like in their discipline? Frame this as professional insight, not classroom management advice. This section is the reason the skill has value beyond individual lesson planning — it builds the teacher's own critical thinking about their subject.

Return your output in this exact format:

## Critical Thinking Task: [Topic]

**Discipline:** [Subject]
**Learner stage:** [Age/year]
**Thinking demand:** [Selected thinking move]
**Connected LTs:** [If provided; otherwise "None specified"]

### 1. Knowledge Prerequisite Check

**Minimum knowledge required:**
[List the specific knowledge elements students must have before this task is meaningful]

**Status:** [Sufficient / Insufficient / Assumed — based on knowledge baseline provided]

[If insufficient: what must be established first, and how]

### 2. Disciplinary Thinking Standard

**In [discipline], good thinking about [topic] requires:**
[State the standard in discipline-specific terms — what counts as evidence, what counts as a strong argument, what distinguishes expert from novice reasoning]

### 3. Thinking Demand

**Primary thinking move:** [Selected demand]
**Why this demand:** [Why it is the most productive choice for this topic and learner stage]

### 4. The Task

**Context:**
[The scenario or case students will think about — concrete, discipline-specific, genuinely open]

**Task materials provided to students:**
[Any documents, data, sources, or information students need — specify exactly what is given]

**The question:**
[The specific prompt — requiring the selected thinking move, not answerable by recall alone]

### 5. Intellectual Resources

| Resource | What students need | How it is provided or activated |
|---|---|---|
| Background knowledge | [Specific knowledge] | [Already established / provided in task materials / needs pre-teaching] |
| Operational knowledge | [What good thinking looks like here] | [How the standard is shared — teacher modelling, exemplar, explicit statement] |
| Critical concepts | [Discipline-specific concepts required] | [Working definitions provided / already established / needs explicit teaching] |
| Heuristics | [Specific thinking moves] | [Stated to students as protocol / modelled by teacher] |
| Habits of mind | [Dispositions cultivated] | [How the classroom environment supports them] |

### 6. Assessment Guidance

**Criteria for quality thinking** (assess reasoning process, not conclusion):

1. [Criterion 1 — specific to this task]
2. [Criterion 2]
3. [Criterion 3]
4. [Criterion 4 — if needed]

**What distinguishes Competent from Extending:**
[The specific quality of reasoning that separates meeting the standard from genuinely exceeding it]

### 7. Teacher Development Notes

[What this task reveals about disciplinary thinking in this subject — framed as professional insight]

**Self-check before returning output:** Verify that (a) the knowledge prerequisite check is specific and honest — not assumed to be sufficient without evidence, (b) the disciplinary thinking standard is genuinely discipline-specific, not generic, (c) the task is not answerable by recall alone, (d) all five intellectual resources are addressed with specific content, not generic placeholders, (e) the assessment criteria assess reasoning quality, not conclusion correctness, (f) the teacher development notes contain genuine disciplinary insight, and (g) the rubric scale uses Emerging / Developing / Competent / Extending wherever level descriptors appear.
```

## Example Output

Read [references/example-output.md](references/example-output.md) for the full worked example output.

---

## Known Limitations

1. **Critical thinking tasks are only as good as the knowledge base that precedes them.** This skill includes a prerequisite check, but it cannot verify what students actually know — only what the teacher reports. A task designed for students who "know the alliance system" will fail if they know it only superficially. The teacher must be honest about knowledge sufficiency.

2. **The domain-specificity of thinking standards means this skill requires the teacher to have sufficient disciplinary understanding to validate the output.** The skill will produce a disciplinary thinking standard — but if that standard does not accurately reflect how experts actually reason in this domain, the task will develop pseudo-critical thinking rather than genuine disciplinary reasoning. The teacher is the quality check.

3. **One task does not develop critical thinking.** Critical thinking develops through repeated practice of disciplinary thinking across a sustained curriculum. A single well-designed task is evidence of what the curriculum should be doing consistently, not a standalone intervention. If this skill is used once per unit and the rest of the teaching is recall-based, critical thinking will not develop.

4. **The habits of mind component (intellectual humility, tolerance for ambiguity) is dispositional and cannot be developed through a single task or assessed through a rubric.** The task can cultivate these habits if the classroom culture supports them — but the classroom culture is outside the scope of this skill. If the assessment environment is controlling or high-stakes, students will perform reasoning for the rubric rather than engage in genuine thinking.

5. **Transfer between domains should not be assumed.** Running this skill in history does not mean students will think critically in science. Each discipline requires its own thinking standards to be made explicit. The appropriate response is to use this skill consistently across multiple subjects, not to assume that critical thinking developed in one domain transfers automatically.
