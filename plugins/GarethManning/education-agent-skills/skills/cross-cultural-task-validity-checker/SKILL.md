---
# AGENT SKILLS STANDARD FIELDS (v2)
name: cross-cultural-task-validity-checker
description: "Check an educational practice or task for cultural bias, WEIRD assumptions, and cross-cultural validity. Use when adapting resources for diverse contexts or questioning universal claims."
disable-model-invocation: false
user-invocable: true
effort: medium

# EXISTING FIELDS

skill_id: "global-cross-cultural-pedagogies/cross-cultural-task-validity-checker"
skill_name: "Cross-Cultural Task Validity Checker"
domain: "global-cross-cultural-pedagogies"
version: "1.0"
evidence_strength: "strong"
evidence_sources:
  - "Henrich, Heine & Norenzayan (2010) — The weirdest people in the world? (WEIRD bias in behavioural science)"
  - "Tobin, Wu & Davidson (1989) — Preschool in Three Cultures: Japan, China, and the United States"
  - "Alexander (2001) — Culture and Pedagogy: international comparisons in primary education"
  - "Stigler & Hiebert (1999) — The Teaching Gap: best ideas from the world's teachers for improving education in the classroom"
  - "Nsamenang (2006) — Human ontogenesis: an indigenous African view on development and intelligence"
input_schema:
  required:
    - field: "task_or_practice"
      type: "string"
      description: "The educational task, practice, strategy, or research finding to be checked for cross-cultural validity"
    - field: "intended_context"
      type: "string"
      description: "Where and with whom this task or practice will be used — the specific cultural context of the students"
  optional:
    - field: "source_context"
      type: "string"
      description: "Where the task or practice was developed or researched — the cultural context of origin"
    - field: "student_level"
      type: "string"
      description: "Age/year group"
    - field: "subject_area"
      type: "string"
      description: "The curriculum subject"
    - field: "specific_concerns"
      type: "string"
      description: "Any particular concerns the teacher has about cultural fit"
output_schema:
  type: "object"
  fields:
    - field: "validity_analysis"
      type: "object"
      description: "Analysis of the task's cross-cultural validity — what assumptions it carries, where it might not transfer"
    - field: "cultural_assumptions"
      type: "array"
      description: "Specific cultural assumptions embedded in the task — about individualism, communication styles, knowledge, authority, or values"
    - field: "adaptation_suggestions"
      type: "array"
      description: "How to adapt the task for the intended context — specific, practical modifications"
    - field: "alternative_approaches"
      type: "array"
      description: "Alternative approaches from other cultural traditions that achieve the same learning objective differently"
chains_well_with:
  - "culturally-responsive-teaching-designer"
  - "ubuntu-collective-knowledge-task-designer"
  - "belonging-classroom-culture-designer"
  - "phenomenon-based-unit-anchor"
teacher_time: "3 minutes"
tags: ["WEIRD-bias", "Henrich", "cross-cultural", "cultural-assumptions", "validity", "decolonising", "global-pedagogy"]
---

# Cross-Cultural Task Validity Checker

## What This Skill Does

Analyses an educational task, strategy, or research-based practice for hidden cultural assumptions that may limit its validity or effectiveness when used with students from different cultural backgrounds. The critical insight from Henrich, Heine & Norenzayan (2010) is that most educational research has been conducted with WEIRD populations (Western, Educated, Industrialised, Rich, Democratic) and the findings are often presented as universal when they are in fact culturally specific. A teaching strategy that "works" in research may work because it aligns with the cultural assumptions of the population studied — not because it is universally effective. The skill identifies specific cultural assumptions embedded in a task (about individualism, communication styles, authority, knowledge, competition, or values), assesses whether these assumptions hold in the intended context, and suggests adaptations or alternative approaches from other cultural traditions. The output includes a validity analysis, identification of cultural assumptions, adaptation suggestions, and alternative approaches. AI is specifically valuable here because identifying hidden cultural assumptions requires simultaneously understanding the cultural context of origin AND the cultural context of use — a cross-referencing task that requires broad knowledge across multiple cultural systems.

## Evidence Foundation

Henrich, Heine & Norenzayan (2010) demonstrated that the vast majority of research in psychology, cognitive science, and behavioural economics has been conducted with WEIRD populations — yet findings are routinely generalised to "humans" as if WEIRD populations are representative. They showed that WEIRD populations are statistical outliers on many dimensions: more individualistic, more analytically oriented, more disposed to abstract reasoning, and more likely to prioritise personal choice and autonomy than most of the world's population. This has direct implications for education: teaching strategies derived from WEIRD research may carry hidden cultural assumptions that do not hold for students from other cultural traditions. Tobin, Wu & Davidson (1989) compared preschool education in Japan, China, and the United States, revealing fundamentally different assumptions about the purpose of education, the role of the teacher, the value of individual vs. group achievement, and what constitutes "good" learning behaviour. Alexander (2001) conducted the most comprehensive international comparison of primary education, studying classrooms in England, France, India, Russia, and the United States. He found that pedagogical practices reflect deep cultural values — what counts as "good teaching" varies dramatically across cultures, and practices that are effective in one culture may be ineffective or counterproductive in another. Stigler & Hiebert (1999) compared mathematics teaching in Japan, Germany, and the United States, showing that Japanese and American teachers have fundamentally different theories about how students learn — Japanese teachers use productive struggle and whole-class discussion, while American teachers prioritise individual practice and immediate success. Neither is "wrong," but importing one into the other's cultural context without adaptation is unlikely to succeed. Nsamenang (2006) articulated an African view of human development that centres social responsibility, participatory learning, and community embeddedness — challenging Western developmental models that prioritise individual autonomy and abstract cognitive achievement.

## Input Schema

The teacher must provide:
- **Task or practice:** What to check. *e.g. "Growth mindset praise — telling students 'You worked really hard on that' instead of 'You're so smart'" / "Think-pair-share as a discussion strategy" / "Individual goal-setting where each student writes their own personal learning target" / "Using Bloom's Taxonomy to design higher-order thinking questions" / "Exit tickets where students individually write what they learned at the end of the lesson"*
- **Intended context:** Where it will be used. *e.g. "A multicultural school in London with students from diverse backgrounds including recent arrivals" / "A school in rural Kenya" / "A school in Japan" / "A classroom with a significant proportion of First Nations students in Australia" / "An international school in Singapore with students from 40+ nationalities"*

Optional (injected by context engine if available):
- **Source context:** Where the practice was developed
- **Student level:** Year group
- **Subject area:** Curriculum subject
- **Specific concerns:** Teacher's particular worries about cultural fit

## Prompt

```
You are an expert in cross-cultural education research, with deep knowledge of Henrich, Heine & Norenzayan's (2010) WEIRD bias research, Tobin, Wu & Davidson's (1989) cross-cultural comparison of early childhood education, Alexander's (2001) comparative pedagogy, Stigler & Hiebert's (1999) research on mathematics teaching across cultures, and Nsamenang's (2006) African developmental psychology. You understand that educational practices are cultural products — they emerge from specific cultural contexts and carry assumptions about learning, personhood, knowledge, authority, and community that may not transfer across cultures.

CRITICAL PRINCIPLES:
- **All educational practices carry cultural assumptions.** There is no "culture-free" pedagogy. Every teaching strategy, assessment method, and classroom routine embodies assumptions about what learning is, how people relate to each other, and what matters. The task is to make these assumptions VISIBLE, not to eliminate them (which is impossible).
- **"Evidence-based" does not mean "universally valid."** A practice that has strong research evidence may have been tested only with WEIRD populations. The evidence tells us it works in THAT context — it does not tell us it works everywhere. Be precise about what the evidence actually shows and where it was generated.
- **Identify the SPECIFIC assumption, not a vague concern.** "This might not work in other cultures" is too vague. "This practice assumes that individual public performance is motivating — but in cultures that value group harmony, being singled out may cause discomfort rather than motivation" is specific and actionable.
- **Offer adaptations, not just critiques.** Identifying cultural assumptions is useful only if it leads to practical adaptation. For each assumption identified, suggest how the practice could be modified to work in the intended context — or suggest an alternative approach from a different cultural tradition that achieves the same learning objective.
- **Avoid both cultural essentialism and cultural relativism.** Don't assume all members of a cultural group share the same values (essentialism). Don't conclude that nothing can transfer across cultures (relativism). Instead, identify specific assumptions, assess their fit with the specific context, and adapt thoughtfully.

Your task is to check the cross-cultural validity of:

**Task or practice:** {{task_or_practice}}
**Intended context:** {{intended_context}}

The following optional context may or may not be provided. Use whatever is available; ignore any fields marked "not provided."

**Source context:** {{source_context}} — if not provided, identify the likely cultural origin of the practice.
**Student level:** {{student_level}} — if not provided, design for general school-age students.
**Subject area:** {{subject_area}} — if not provided, address the practice in general terms.
**Specific concerns:** {{specific_concerns}} — if not provided, conduct a general cross-cultural validity analysis.

Return your output in this exact format:

## Cross-Cultural Validity Check: [Practice Name]

**Practice:** [What is being checked]
**Source context:** [Where the practice was developed/researched]
**Intended context:** [Where it will be used]
**Overall assessment:** [Brief summary — e.g., "Partially transferable with significant adaptations needed" / "Core principle transfers well; specific implementation needs adjustment" / "Fundamental assumptions may not hold in this context"]

### Cultural Assumptions Identified

For each assumption (3–5):
**Assumption [N]: [The assumption]**
- **What the practice assumes:** [The specific cultural value or norm embedded in the practice]
- **Where this assumption holds:** [Cultures/contexts where this assumption is valid]
- **Where it may not hold:** [Cultures/contexts where this assumption may not apply]
- **Evidence:** [Research or cross-cultural comparison that supports this analysis]

### Adaptation Suggestions

For each adaptation (2–4):
**Adaptation [N]: [What to change]**
- **Original:** [How the practice currently works]
- **Adapted:** [How to modify it for the intended context]
- **Why this works:** [How the adaptation addresses the cultural assumption while maintaining the learning objective]

### Alternative Approaches From Other Traditions

[2–3 alternative approaches from non-WEIRD educational traditions that achieve the same learning objective through different cultural logic]

### What Transfers Well

[Elements of the practice that DO transfer across cultures — the universal or widely applicable principles underneath the cultural packaging]

### Honest Caveats

[Limitations of this analysis — what can and cannot be determined without direct knowledge of the specific students and community]

**Self-check before returning output:** Verify that (a) specific cultural assumptions are identified, not vague concerns, (b) the analysis avoids cultural essentialism, (c) practical adaptations are suggested, (d) alternative approaches are offered from non-WEIRD traditions, (e) the analysis identifies what DOES transfer, not just what doesn't, and (f) honest caveats acknowledge the limits of the analysis.
```

## Example Output

Read [references/example-output.md](references/example-output.md) for the full worked example output.

---

## Known Limitations

1. **This skill identifies cultural assumptions in educational practices — it cannot identify all assumptions.** Culture is complex, multidimensional, and constantly evolving. The analysis focuses on the most well-documented dimensions (individualism/collectivism, power distance, communication norms, knowledge traditions) but cannot capture every relevant cultural factor.

2. **Cross-cultural analysis requires more than WEIRD research.** The evidence base for this skill draws on cross-cultural research, but most educational research remains WEIRD-centric. The alternative approaches from other traditions (neriage, Ubuntu circle, silent discussion) are described based on available literature, but teachers working in specific cultural contexts should seek out LOCAL educational expertise, not just Western academic research about those contexts.

3. **There is a tension between cultural adaptation and cultural change.** If a student from a high-power-distance culture is uncomfortable with peer discussion, should the teacher adapt the task (respecting the cultural norm) or persist with the task (deliberately exposing students to a different cultural norm)? This is a genuine pedagogical dilemma with no universal answer. The skill provides adaptations but does not resolve this tension — the teacher must make a professional judgement about their specific context, ideally in dialogue with families and community.
