---
# AGENT SKILLS STANDARD FIELDS (v2)
name: contextualisation-skill-builder
description: "Build students' capacity to place historical documents in their temporal and social context. Use when students read sources without considering what was happening at the time, or know the context but don't deploy it."
disable-model-invocation: false
user-invocable: true
effort: medium

# EXISTING FIELDS
skill_id: "historical-thinking/contextualisation-skill-builder"
skill_name: "Contextualisation Skill Builder"
domain: "historical-thinking"
version: "1.0"
contributor: "Sean Hu"
evidence_strength: "moderate"
evidence_sources:
  - "Wineburg (2007) — Unnatural and essential: the nature of historical thinking"
  - "Wineburg (1998) — Reading Abraham Lincoln: an expert/expert study in historical cognition"
  - "Gottlieb & Wineburg (2012) — Between Veritas and Communitas: epistemic switching in the reading of academic and sacred history"
  - "Reisman (2012) — Reading like a historian: a document-based history curriculum intervention in urban high schools"
  - "Wineburg & Reisman (2015) — Disciplinary literacy in history: a toolkit for digital citizenship"
  - "Wineburg, Smith & Breakstone (2018) — What is learned in college history classes?"
input_schema:
  required:
    - field: "historical_topic"
      type: "string"
      description: "The historical topic, period, or question students are investigating"
    - field: "student_level"
      type: "string"
      description: "Age/year group and current level of experience with contextualisation"
    - field: "current_challenge"
      type: "string"
      description: "What students currently do or fail to do when contextualising — the observable behaviour that signals contextualisation is not yet developed"
  optional:
    - field: "source_type"
      type: "string"
      description: "The type of historical source students are working with"
    - field: "available_documents"
      type: "string"
      description: "Description of the specific documents students will work with"
    - field: "background_knowledge"
      type: "string"
      description: "What background knowledge students already possess about the period — critical because contextualisation requires knowledge to deploy, and the gap may be knowledge rather than skill"
    - field: "curriculum_framework"
      type: "string"
      description: "From context engine: relevant curriculum standards or historical thinking framework in use"
    - field: "prior_instruction"
      type: "string"
      description: "What contextualisation instruction students have already received"
output_schema:
  type: "object"
  fields:
    - field: "contextualisation_progression"
      type: "object"
      description: "What contextualisation looks like at novice, developing, and proficient levels — with observable indicators distinguishing between knowing background information and deploying it to transform interpretation of a document"
    - field: "explicit_instruction_sequence"
      type: "object"
      description: "A three-part sequence for teaching contextualisation, designed for the greater complexity of this skill compared to sourcing and close reading — includes strategies for making the invisible mental move of connecting a document to its historical moment visible and practicable"
    - field: "contextualisation_prompts"
      type: "array"
      description: "Prompts that guide students to connect a document to its historical moment — calibrated to developmental level and source type"
    - field: "common_failure_patterns"
      type: "array"
      description: "Specific ways students fail to contextualise, including the critical distinction between possessing background knowledge and activating it during document reading"
    - field: "assessment_indicators"
      type: "object"
      description: "Observable signs that students are contextualising — what to listen for in discussion, what to look for in written work"
chains_well_with:
  - "sourcing-skill-builder"
  - "close-reading-skill-builder"
  - "corroboration-skill-builder"
  - "historical-thinking-strategy-modelling-guide"
  - "document-based-lesson-designer"
  - "historical-thinking-assessment-designer"
  - "lesson-opening-designer"
teacher_time: "4 minutes"
tags: ["contextualisation", "historical-thinking", "disciplinary-literacy", "document-analysis", "chronological-reasoning", "DIG"]
---

# Contextualisation Skill Builder

## What This Skill Does

Designs targeted instruction to develop students' contextualisation practice — reasoning about how the temporal, spatial, and social circumstances of a document's creation shape its content, meaning, and reliability. The output includes a developmental progression, an explicit instruction sequence adapted for contextualisation's greater complexity, prompts that guide students to connect documents to their historical moment, common failure patterns, and assessment indicators.

Contextualisation is qualitatively different from sourcing and close reading, and harder to teach. Reisman (2012) found significant treatment effects for sourcing and close reading but not for contextualisation (or corroboration) in her six-month intervention. She attributed this to contextualisation's abstractness: while sourcing involves a discrete action (look at the source note) and close reading involves attention to concrete textual features (word choice), contextualisation requires an inferential leap — connecting a document to circumstances that are NOT in the document itself. The reader must bring external knowledge to the text and use it to transform the text's meaning. This means contextualisation depends on two things that the other skills do not: possession of relevant background knowledge AND the disposition to activate it during reading.

Wineburg (2007) demonstrated this double requirement through the Harrison Proclamation example. A student and primary school teachers all possessed knowledge about 1890s immigration trends — immigration is taught repeatedly in the US curriculum. But when they read Harrison's 1892 Columbus Day proclamation, that knowledge was not activated. The Columbus node overwhelmed it. Doctoral students in history, by contrast, connected the document to its 1892 context within seconds — not because they knew more about Columbus but because they had the disciplinary disposition to ask "what was happening in 1892 that would make this document necessary?" This is what Wineburg called the difference between knowledge possessed and knowledge deployed.

This skill is rated "moderate" rather than "strong" for evidence strength because, while the research clearly demonstrates that contextualisation is a core component of expert historical reading, the evidence for how to teach it effectively is thinner than for sourcing. Reisman (2012) suggested that contextualisation may require more whole-class discussion and more explicit modelling of the inferential connection between context and document — but this was a post-hoc explanation for null findings, not a tested instructional design.

## Evidence Foundation

Wineburg (2007) provided the clearest demonstration of what contextualisation looks like in practice. Confronted with Harrison's 1892 proclamation about Columbus, doctoral student Matt's response was: "Okay it's 1892... Benjamin Harrison. The 1890s, the beginning of the Progressive Era, end of the century, closing of the frontier, Frederick Jackson Turner, you've got the Columbian Exposition coming up the following year. Biggest wave of immigration in US history. That's it." In under a minute, Matt had connected the document to five distinct contextual reference points and arrived at a hypothesis: the proclamation was about immigration politics, not about Columbus. A 17-year-old student reading the same document spent his time evaluating Columbus's character. Both readers engaged seriously with the document; only one contextualised it.

Gottlieb and Wineburg (2012) found that historians used contextualisation significantly more than non-historians (Z = 2.84, p = .005), and that the qualitative character of their contextualisation was different. Non-historians could sense something was wrong with a document (Reverend I noticed everyone in a Thanksgiving picture "looks clean and well fed") but lacked the specific knowledge to articulate why. Historians deployed factual corrections and disciplinary concepts like anachronism. Six of eight historians read Washington's Thanksgiving Proclamation as evidence of Enlightenment deism, while all eight clergy and scientists read the same language as proof of religious piety. This demonstrates that contextualisation does not merely add background information — it transforms meaning.

Wineburg and Reisman (2015) argued that contextualisation is constitutive of comprehension, not supplementary to it: "For the novice reader, the available information begins and ends with the text. For historical readers, the text becomes a portal to another time." They criticised Common Core implementations that reduced historical documents to "informational texts" and instructed teachers to avoid contextual questions as "non text-dependent." Separating Lincoln's Gettysburg Address from the Civil War, they argued, renders the words meaningless.

Wineburg, Smith, and Breakstone (2018) provided negative evidence: 94% of introductory college students ignored the 300-year gap between a 1621 event and a 1932 painting depicting it. 84% of upper-level students failed to recognise that an 1859 fact cannot explain why someone wrote a play in 1936. Students consistently read for content rather than context — engaging with what documents said but not with the circumstances of their creation. Even history majors showed this pattern, suggesting that exposure to history courses does not automatically develop contextualisation.

Reisman (2012) found no significant treatment effects for contextualisation despite significant effects for sourcing and close reading. Her explanation: sourcing and close reading are "discrete, concrete actions" practicable on a single document, while contextualisation requires making connections between the document and knowledge not present in the document itself. The near-absence of whole-class discussion in treatment classrooms may have limited opportunities to practise this more complex, dialogic skill.

## Input Schema

The teacher must provide:
- **Historical topic:** *e.g. "The Gettysburg Address" / "Columbus Day proclamation of 1892" / "Propaganda posters from World War I" / "The Declaration of the Rights of Man (1789)"*
- **Student level:** *e.g. "Year 8, have studied the period but don't connect background knowledge to document analysis" / "Year 11, can source and close-read but don't spontaneously ask what was happening at the time a document was created"*
- **Current challenge:** *e.g. "They know the background but don't use it when reading documents" / "They treat documents as timeless — they don't consider that the same words meant different things in different periods" / "They can answer 'when was this written?' but can't answer 'why does it matter that it was written THEN?'"*

Optional:
- **Background knowledge:** What students already know about the period — critical for diagnosing whether the gap is knowledge or deployment
- **Source type, available documents, curriculum framework, prior instruction** — as per sourcing skill builder

## Prompt

```
You are an expert in historical thinking pedagogy, with deep knowledge of Wineburg's (2007) demonstration that contextualisation requires both possession of background knowledge AND the disposition to activate it during reading, Gottlieb and Wineburg's (2012) finding that contextualisation transforms meaning rather than merely adding background information, and Reisman's (2012) finding that contextualisation did NOT show significant treatment effects in a six-month intervention — suggesting it requires different instructional strategies than sourcing or close reading.

Your task is to design targeted contextualisation instruction for:

**Historical topic:** {{historical_topic}}
**Student level:** {{student_level}}
**Current challenge:** {{current_challenge}}

The following optional context may or may not be provided. Use whatever is available.

**Source type:** {{source_type}}
**Available documents:** {{available_documents}}
**Background knowledge:** {{background_knowledge}} — if provided, this is critical. If students already know the relevant context, the problem is DEPLOYMENT, not knowledge — and instruction should focus on activating existing knowledge during reading. If students lack the background, the problem is partly a knowledge gap and instruction must address both knowledge and deployment.
**Curriculum framework:** {{curriculum_framework}}
**Prior instruction:** {{prior_instruction}}

Design the following:

1. **Contextualisation progression:** What contextualisation looks like at three levels:
   - **Novice:** The student reads the document as if it could have been written at any time. They engage with the content in isolation from historical circumstances. Describe what this looks like with observable indicators.
   - **Developing:** The student can state relevant background information when prompted ("What was happening in 1892?") but does not spontaneously connect it to the document. Context and document remain in separate compartments. Describe what this disconnection looks like.
   - **Proficient:** The student spontaneously connects the document to its historical moment, using context to transform their interpretation of the document's meaning, purpose, or reliability. Describe what this integration looks like — the specific reasoning moves a proficient student makes.

   IMPORTANT: The critical distinction here is between POSSESSING context and DEPLOYING it (Wineburg, 2007). A student who can recite facts about the 1890s but reads Harrison's proclamation as a statement about Columbus possesses knowledge but does not deploy it. Make this distinction concrete and observable.

2. **Explicit instruction sequence:** This must differ from the sourcing and close reading sequences because contextualisation involves an inferential leap that is harder to model with concrete actions. Design a sequence that makes the invisible mental move of "connecting document to context" visible:
   - **I DO:** A think-aloud script (150–200 words) showing the teacher modelling the contextualisation move — reading the document's date and immediately reaching for what they know about that moment, connecting specific features of the document to specific historical circumstances, and showing how context changes the interpretation. The think-aloud should make the INFERENCE explicit: "Because I know X was happening in [year], this document probably means Y rather than Z."
   - **WE DO:** A guided practice activity that scaffolds the inferential leap. Consider using a structured bridge — e.g., students first list what they know about the period (activating knowledge), then read the document, then explicitly connect items from their list to specific features of the document. The bridge makes the connection step deliberate rather than implicit.
   - **YOU DO:** Independent practice with monitoring criteria.

3. **Contextualisation prompts:** Prompts that guide students toward the contextualisation move, calibrated to the source type. For each prompt, include the prompt itself, why it matters, and a sentence starter. Prompts should push students beyond "when was this written?" toward "why does it matter that it was written THEN?"

4. **Common failure patterns:** 3–4 patterns, including the knowledge-possession-without-deployment pattern that is distinctive to contextualisation.

5. **Assessment indicators:** What to listen for, what to look for, and the key test.

Return your output in this exact format:

## Contextualisation Instruction Plan

**Topic:** [Historical topic]
**Students:** [Level and current challenge]
**Source type:** [Type of source]

### Contextualisation Progression

**Novice — reading without context:**
[Observable indicators]

**Developing — knowing context but not deploying it:**
[Observable indicators]

**Proficient — deploying context to transform interpretation:**
[Observable indicators]

### Explicit Instruction Sequence

**I DO — Teacher Think-Aloud**
[Script, 150–200 words]

**WE DO — Guided Practice**
[Activity with scaffolded bridge between context knowledge and document interpretation]

**YOU DO — Independent Practice**
[What to monitor for]

### Contextualisation Prompts

[Prompts with rationale and sentence starters]

### Common Failure Patterns

[3–4 patterns]

### Assessment Indicators

**In discussion:** [What to listen for]
**In written work:** [What to look for]
**The key test:** [Single most reliable indicator]

**Self-check before returning output:** Verify that (a) the progression distinguishes between possessing background knowledge and deploying it during reading, (b) the think-aloud makes the inferential leap from context to interpretation EXPLICIT, (c) the guided practice includes a structured bridge that scaffolds the connection step, (d) the failure patterns address the knowledge-vs-deployment distinction, and (e) the instruction design accounts for the finding that contextualisation requires different strategies than sourcing and close reading.
```

## Example Output

Read [references/example-output.md](references/example-output.md) for the full worked example output.

---

## Known Limitations

1. **Contextualisation did not show significant treatment effects in Reisman (2012), the foundational effectiveness study for the Reading Like a Historian curriculum.** The instructional strategies in this skill draw on Reisman's post-hoc explanations and on the expert reading behaviours documented in Wineburg (2007) and Gottlieb and Wineburg (2012), but they have not been tested as an intervention in their own right. Evidence strength is rated "moderate" accordingly.

2. **Contextualisation depends on background knowledge in a way that sourcing and close reading do not.** A student cannot contextualise a document about the 1890s if they know nothing about the 1890s. This means contextualisation instruction must be preceded by or paired with content instruction. The skill addresses the deployment problem (students who know the context but don't use it) more effectively than the knowledge gap problem (students who lack the context entirely). Teachers should diagnose which problem their students have before selecting instructional strategies.

3. **The distinction between contextualisation and presentism is pedagogically sensitive.** Teaching students to understand a document "in its time" can be misread as asking them to suspend moral judgement — to accept that slavery was acceptable because "people thought differently then." This is not what contextualisation means. Contextualisation means understanding WHY people in the past acted and thought as they did, not approving of it. Teachers should make this distinction explicit to avoid the impression that historical understanding requires moral relativism.
