## Example Output

**Scenario:** *Learning objective: "Understanding the difference between area and perimeter — when to use each, how to calculate each, and why they are independent (a shape can have a large area but small perimeter, and vice versa)" / Current assessment approach: "I teach area and perimeter in separate lessons, then give a worksheet with 20 calculation questions (10 area, 10 perimeter). I mark them and reteach if more than a third of the class got fewer than 7/10 on either section. The main problem is that students can calculate both correctly on the worksheet but CONFUSE them on tests — they use the perimeter formula when asked for area, or vice versa. Calculation isn't the issue; knowing WHICH calculation to use is." / Student level: "Year 6" / Subject area: "Mathematics — measurement" / AI system capabilities: "AI tutoring system that can present problems, accept free-text and multiple-choice responses, time student responses, deliver feedback, and adapt problem selection. Can also show images/diagrams of shapes." / Assessment frequency: "Continuous"*

---

## Formative Assessment Loop: Area vs. Perimeter

**Objective:** Understanding when to use area vs. perimeter, how to calculate each, and why they are independent
**Current approach:** Separate teaching → mixed calculation worksheet → mark and reteach
**Redesigned approach:** Continuous assessment loop that probes WHICH calculation to use (not just whether the calculation is correct), using diagnostic questions that separate conceptual understanding from procedural fluency

### Loop Architecture

**Inner Loop (within each problem):**

Step 1 — **Identification check:** Before the student calculates anything, the system asks: "Is this an area question or a perimeter question? How do you know?" This is the CRITICAL assessment point. The most common error (using the wrong formula) occurs at THIS step, not during calculation. The system assesses the student's conceptual identification before allowing them to proceed.

Step 2 — **Method check:** After identification, the system asks: "What will you calculate? Describe your method in one sentence." This reveals whether the student knows the procedure for the identified concept. A student who correctly identifies "area" but describes "I'll add up all the sides" has a procedural error despite correct identification.

Step 3 — **Calculation check:** The student performs the calculation. The system checks the numerical answer. If correct, proceed. If incorrect, determine whether the error is arithmetic (calculation mistake with correct method) or conceptual (wrong method applied).

Step 4 — **Units check:** The system checks whether the student has used correct units (cm² for area, cm for perimeter). Incorrect units may reveal conceptual confusion even when the numerical answer is correct.

**Outer Loop (every 5 problems):**

After every 5 problems, the system reviews the pattern of inner-loop responses:
- **If identification accuracy ≥ 80%:** Advance difficulty (more complex shapes, word problems, comparison questions)
- **If identification accuracy < 60%:** Switch to concept-building tasks (compare shapes with same perimeter but different areas)
- **If identification accurate but calculation often wrong:** Provide calculation practice with the correctly identified concept
- **If mixed pattern:** Present a diagnostic question designed to pinpoint the specific confusion

### Elicitation Strategies

**Strategy 1: Identification-First Questions**
- **What it assesses:** Whether the student knows WHICH measurement is being asked for
- **How it works:** Present a word problem and ask "Is this asking for area or perimeter?" BEFORE asking for the calculation. This separates conceptual identification from procedural execution.
- **Example:** "A farmer wants to build a fence around a rectangular field that is 20m long and 15m wide. Is this an area question or a perimeter question?" Then, separately: "Calculate the answer."
- **What to look for:** Students who correctly identify "perimeter" (it's about fencing = going around the outside) vs. students who say "area" (they may be triggered by the word "field" or the two dimensions)

**Strategy 2: Diagnostic Multiple Choice**
- **What it assesses:** The specific misconception behind a wrong answer
- **How it works:** Present a problem where each wrong answer maps to a specific error. The student's choice reveals their reasoning, not just their accuracy.
- **Example:** "A rectangle is 8cm long and 5cm wide. What is its area?" Options: (a) 40 cm² [correct], (b) 26 cm [calculated perimeter instead], (c) 26 cm² [calculated perimeter but used area units], (d) 13 cm [calculated half-perimeter]. Each wrong answer diagnoses a different problem.
- **What to look for:** (b) = calculated the wrong measure. (c) = calculated the wrong measure AND doesn't understand what the units mean. (d) = partial perimeter understanding.

**Strategy 3: Concept Comparison Tasks**
- **What it assesses:** Whether the student understands that area and perimeter are INDEPENDENT
- **How it works:** Show two shapes and ask "Which has the bigger area? Which has the bigger perimeter?" where the answers are DIFFERENT (one has bigger area, the other has bigger perimeter). This tests the deepest conceptual understanding.
- **Example:** Shape A: 10cm × 2cm rectangle (area 20, perimeter 24). Shape B: 5cm × 5cm square (area 25, perimeter 20). "Which has the bigger area? Which has the bigger perimeter?" Correct: B has bigger area, A has bigger perimeter.
- **What to look for:** Students who say the same shape for both questions probably believe area and perimeter are correlated ("bigger shape = bigger everything"). This is the most important misconception to address.

**Strategy 4: Confidence-Calibrated Responses**
- **What it assesses:** Metacognitive accuracy — whether the student knows what they know
- **How it works:** After answering, student rates confidence (sure / think so / guessing). The system tracks calibration: high confidence + wrong answer = misconception (they believe something incorrect). Low confidence + right answer = fragile knowledge (they got lucky or are uncertain).
- **Example:** Student confidently says "perimeter" for a fencing question → correct and confident = solid understanding. Student uncertainly says "perimeter" → correct but uncertain = developing understanding, needs more practice.
- **What to look for:** Consistent high-confidence errors signal firmly held misconceptions that need direct confrontation, not just more practice.

### Interpretation Framework

| Evidence Pattern | What It Probably Means | Confidence | Instructional Response |
|---|---|---|---|
| Correct identification, correct calculation, correct units | Solid understanding of this problem type | High | Increase difficulty — more complex shapes, multi-step problems, or comparison tasks |
| Correct identification, wrong calculation | Procedural gap, not conceptual confusion | High | Provide calculation scaffolding — the student knows WHAT to do but makes arithmetic errors |
| Wrong identification (area↔perimeter confusion) | Core conceptual confusion — the student doesn't reliably distinguish the two concepts | High | STOP calculation practice. Switch to concept-building: comparisons, definitions, visual demonstrations, real-world contexts |
| Correct identification on simple problems, wrong on word problems | Fragile conceptual knowledge — can identify in explicit contexts but not in applied contexts | Moderate | More word problems with explicit identification prompts ("Is this about covering a surface or going around the edge?") |
| Correct answer but wrong units (e.g., 40 cm instead of 40 cm²) | May understand the concept but not the mathematical representation of dimensions | Moderate | Direct teaching on why area uses squared units (it measures the number of unit squares) |
| Same answer for "bigger area" and "bigger perimeter" comparison | Believes area and perimeter are correlated | High | Key intervention: multiple examples showing shapes where area increases but perimeter decreases (and vice versa) |
| High confidence + consistent errors | Firmly held misconception | High | Cognitive conflict: present a case that contradicts their belief and ask them to explain the contradiction |
| Low confidence + correct answers | Developing but fragile understanding | Moderate | More practice with immediate positive feedback to build confidence alongside competence |

### Response Actions

**Action 1: Concept-Building Mode (triggered by identification errors)**
The AI switches from calculation practice to concept-building activities:
- Show a rectangle and ask "What does area mean for this shape? What does perimeter mean? Show me by pointing/highlighting." (Area = inside surface, perimeter = outside edge)
- Present real-world scenarios: "You want to paint a wall — area or perimeter? You want to put a frame around a picture — area or perimeter? You want to buy carpet for a room — area or perimeter?"
- Use the "same perimeter, different area" demonstration: show three shapes all with perimeter 24cm but very different areas (1×11, 4×8, 6×6). Ask: "How can the perimeter be the same but the areas be different?"

**Action 2: Procedural Consolidation Mode (triggered by correct identification but calculation errors)**
The AI provides scaffolded calculation practice with the CORRECTLY identified concept:
- Area: Show grid overlays so students can count squares before calculating. Fade the grid.
- Perimeter: Show arrows around the outside of the shape before students add. Fade the arrows.
- Both: Provide immediate feedback on the calculation with corrective steps shown.

**Action 3: Integration Mode (triggered by consistent success)**
The AI introduces multi-step and comparison problems:
- "Find BOTH the area and perimeter of this shape. Which is larger? Does that surprise you?"
- "Design a rectangle with an area of 24cm². What perimeter does it have? Can you design a different rectangle with the same area but a different perimeter?"
- Word problems that require the student to determine which measurement is needed from context.

### Teacher Dashboard

The teacher needs to see:

**Class-level overview:**
- % of students in each mode (concept-building / procedural / integration)
- The most common error pattern across the class (if 60% are confusing area and perimeter, this needs a whole-class intervention)
- Students who are stuck (no improvement after 10+ problems in concept-building mode — may need teacher intervention)

**Individual alerts:**
- "Student X has high confidence but 40% identification accuracy — firmly held misconception, may benefit from teacher conversation"
- "Student Y has been in procedural mode for 15 minutes — calculation accuracy not improving, check for underlying number sense gap"
- "Student Z completed all integration tasks — ready for extension (compound shapes, circles, surface area)"

**Key metric: Identification accuracy vs. calculation accuracy.** If the class identification accuracy is below 70% but calculation accuracy is above 80%, the current assessment approach (calculation worksheets) is masking the real problem. The teacher should prioritise conceptual work over more calculation practice.

### Loop Validation

How to check that the assessment loop is working:

1. **Pre-post comparison on identification tasks.** Before the AI loop begins, give a 5-question identification-only quiz (no calculation). After 2 sessions with the AI loop, repeat the quiz. If identification accuracy hasn't improved, the loop's concept-building responses need redesigning.

2. **Transfer test.** After the AI sequence, give a novel problem type that the AI didn't use (e.g., estimating whether a piece of wrapping paper is big enough for a present — requires understanding of area in an unfamiliar context). If students can transfer, the loop is building understanding, not just training on familiar problem formats.

3. **Delayed test.** Two weeks after the AI sequence, give the same identification quiz. If scores have dropped significantly, the loop produced SHORT-TERM performance but not LONG-TERM learning. Consider adding spaced retrieval to the loop (revisiting area/perimeter identification occasionally after the student has moved on).

