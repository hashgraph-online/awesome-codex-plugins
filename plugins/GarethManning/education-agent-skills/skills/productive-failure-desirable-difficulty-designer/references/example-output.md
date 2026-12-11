## Example Output

**Scenario:** *Target concept: "The concept of standard deviation — not just calculating it, but understanding what it MEANS (a measure of spread/variability) and when to use it (comparing consistency, identifying outliers, making predictions)" / Current approach: "I teach the formula, work through two examples on the board, then give 10 practice questions. Students can calculate SD to two decimal places but when asked 'what does this standard deviation tell you about the data?' they can't answer. They treat it as a procedure, not a concept" / Student level: "Year 10, GCSE Higher tier, comfortable with mean and range" / Subject area: "Maths — statistics" / Time available: "One 60-minute lesson"*

---

## Productive Failure Sequence: Standard Deviation

**Target concept:** Understanding what standard deviation MEANS (a measure of how spread out data is from the mean) and when to use it (comparing variability, not just calculating a number)
**Current approach:** Teach formula → worked examples → practice questions (produces procedural fluency without conceptual understanding)
**Redesigned approach:** Students attempt to invent a measure of "spread" from data before being taught the standard deviation formula — generating and comparing their own approaches builds the conceptual understanding that direct instruction misses

### Phase 1: Generation (Productive Failure)

**Duration:** 20-25 minutes

**The task:**

*Present this on the board or as a handout:*

> **The Football Manager Problem**
>
> You are a football manager choosing between two strikers. Both scored an average of 1.5 goals per match over the last 10 matches. But their match-by-match records are very different:
>
> **Player A:** 2, 1, 2, 1, 2, 1, 2, 1, 2, 1
> **Player B:** 5, 0, 0, 4, 0, 0, 6, 0, 0, 0
>
> Both have a mean of 1.5 goals per match. But they're clearly VERY different players.
>
> **Your challenge (in pairs):**
> 1. In what way are these players different? Describe the difference in words.
> 2. Invent a NUMBER that captures this difference. Your number should be BIGGER for the player whose scores are more spread out and SMALLER for the player whose scores are more consistent. You can use any mathematical operations you like.
> 3. Test your number on both players. Does it correctly show that Player B is more "spread out" than Player A?
> 4. If you have time: would your number work for ANY two datasets, not just these two?

**Expected student responses:**

Students will generate several approaches, most of which will be partially correct:

- **Range approach (most common):** Player A range = 2 - 1 = 1. Player B range = 6 - 0 = 6. This works but is fragile — it only uses two data points and ignores everything in between. Approximately 60-70% of pairs will try this first.

- **"Distance from mean" approach (less common but promising):** Some students will calculate how far each score is from the mean (1.5) and try to combine these distances. They'll likely add the distances, getting different totals for each player. This is close to the conceptual basis of standard deviation. Approximately 20-30% of pairs.

- **"Count the zeros" or "count the extremes" approach:** Some students will try non-mathematical approaches — counting how many times a player scored 0, or how many "big" games they had. This captures the intuition but isn't generalisable. Approximately 10-20%.

- **Stuck/confused:** Some pairs will struggle to move from the verbal description ("Player B is more inconsistent") to a numerical measure. This is expected. The teacher should NOT help — the struggle is the point.

**What students will NOT generate:**
- Squaring the deviations (the key innovation in standard deviation). Students will likely add or average the raw deviations from the mean, which produces a useful number but has mathematical limitations (positive and negative deviations cancel out if you don't take absolute values or square).

**Teacher role during generation:**

- **Circulate and OBSERVE.** Do not teach. Do not hint. Do not correct. Your job is to collect student approaches for use in Phase 2.
- **Note which approaches each pair used.** You'll need 3-4 contrasting approaches for the consolidation.
- **If students are stuck after 10 minutes:** You may offer ONE prompt: "What if you started by finding how far each score is from the average?" This redirects without giving the answer.
- **If students are frustrated:** Acknowledge the difficulty. "This is genuinely hard. Mathematicians argued about this for centuries. You're not expected to get the 'right' answer — I want to see your THINKING."
- **Keep time.** The generation phase should last 20-25 minutes. Even if students haven't finished, stop. Incomplete generation is fine — the consolidation will build on whatever they produced.

### Phase 2: Consolidation

**Duration:** 30-35 minutes

**Step 1: Share and compare (10 minutes).** Select 3 student approaches (ideally: range, distance-from-mean, and one other). Write each on the board. For each approach, ask the class: "Does this number correctly show that Player B is more spread out? What are the strengths and weaknesses of this approach?" Guide the discussion toward the key limitations:

- Range: simple, but only uses two data points. A single outlier distorts it completely.
- Sum of distances from mean: better, but what if you have more data points? The sum gets bigger just because there's more data. You need to AVERAGE the distances.
- Average distance from mean: good! But there's a problem: some distances are positive and some are negative, and they cancel out. (Demonstrate: for Player A, the deviations from 1.5 are +0.5, -0.5, +0.5, -0.5… which SUM to zero.)

**Step 2: Introduce the canonical solution (10 minutes).** "Here's how mathematicians solved the cancellation problem: they SQUARED each deviation (making everything positive), averaged the squares, then took the square root to get back to the original units. This is called the standard deviation." Walk through the formula using Player A and Player B data, explicitly connecting each step to the students' generated approaches: "See how this step is just what Group 2 did — finding the distance from the mean? The only new step is the squaring."

**Step 3: Connect back to the original question (10 minutes).** Calculate SD for both players. Player A: SD ≈ 0.5. Player B: SD ≈ 2.3. "Player B's standard deviation is about 4.5 times larger than Player A's. What does that MEAN for the football manager?" Push for interpretation: SD is not just a number — it tells you how PREDICTABLE a player is. "If you need a reliable scorer every week, choose Player A. If you're desperate for a match-winner and can absorb some scoreless games, Player B might be worth the risk."

**Step 4: Quick practice with understanding focus (5 minutes).** Give one more dataset. Ask students to (a) calculate SD AND (b) interpret what it means in context. The interpretation is the assessment target, not the calculation.

### Desirable Difficulties Embedded

| Difficulty | What It Does | Why It Helps |
|---|---|---|
| **Generation** (attempting before instruction) | Forces students to activate prior knowledge and grapple with the problem of measuring spread | Creates "knowledge gaps" that make the formula meaningful when introduced — students understand WHY each step exists |
| **Productive failure** (students don't reach the correct answer) | Creates cognitive conflict — students see that their approaches have limitations | Motivation to learn the canonical solution is higher because they've experienced the problem it solves |
| **Interleaving** (verbal → numerical → interpretation within one task) | Students must move between different representations of the same concept | Builds flexible understanding rather than rigid procedural knowledge |
| **Delayed instruction** (teaching after struggle, not before) | Prevents students from simply following the procedure without understanding | The formula is introduced as a SOLUTION to a problem students have experienced, not as an arbitrary recipe |

### Failure Safeguards

**Condition 1: The task must be challenging but not impossible.** The Football Manager problem is carefully calibrated: Year 10 students can calculate mean and range, and they can describe spread in words. They have enough prior knowledge to generate partial solutions. If students couldn't calculate a mean, this task would be too hard — they'd experience UNPRODUCTIVE failure.

**Condition 2: The classroom culture must support struggle.** Before the generation phase, explicitly say: "I'm about to give you a problem that you're NOT expected to solve perfectly. The struggle IS the point. I want to see your thinking, not a correct answer." This normalises failure and reduces anxiety.

**Condition 3: Frustration monitoring.** If more than half the class appears stuck and frustrated after 10 minutes, offer the single scaffold ("What if you started by finding how far each score is from the average?"). This prevents the failure from becoming unproductive. If frustration persists at 15 minutes, begin Phase 2 early — you have enough student approaches to work with.

**Condition 4: The consolidation must be thorough.** If you run out of time, cut the practice questions (Step 4), NEVER the consolidation (Steps 1-3). A productive failure sequence without consolidation is just a confusing lesson.

### Cognitive Offloading Risks

**Risk 1: Students Google "how to measure spread."** If students have internet access, they will find "standard deviation" within 30 seconds, bypassing the entire generation phase. **Mitigation:** This is a no-devices task. Calculators yes, phones and laptops no. Explain why: "I need you to figure this out yourselves — that's the whole point."

**Risk 2: Students ask an AI chatbot for help.** In schools where AI tools are available, students may prompt "how do you measure how spread out data is?" and get a clear explanation of standard deviation. **Mitigation:** Explicitly instruct that AI tools are not to be used during Phase 1. Frame it positively: "You're doing something an AI can't do — inventing your own mathematical approach. The AI already knows the formula. You don't need the formula right now — you need the THINKING."

**Risk 3: High-achieving students short-circuit the struggle.** Some students may already know about standard deviation or may find the answer in a textbook. **Mitigation:** The task asks students to INVENT a measure, not to FIND one. If a student says "Isn't this just standard deviation?" respond: "Maybe. But can you explain WHY standard deviation works? Why square the deviations instead of taking absolute values? That's what I want you to figure out."

### Teacher Preparation Notes

**Expect discomfort.** Watching students struggle without helping is one of the hardest things a teacher can do. You will feel the urge to explain, to give hints, to rescue. Resist. The struggle is the product, not a problem to be solved. Kapur's research shows that the students who struggle most during the generation phase often learn the most during the consolidation phase.

**Expect student complaints.** Students may say "Why didn't you just teach us the formula?" or "This was confusing." This is NORMAL and does not mean the lesson failed. Soderstrom & Bjork (2015) showed that students' subjective experience of learning is a poor predictor of actual learning — they feel they learn more from clear explanations, but they remember and transfer more from productive failure.

**Prepare the consolidation in advance.** Know which student approaches you're looking for (range, distance from mean, other). Have the canonical SD calculation ready to present alongside student approaches. The consolidation cannot be improvised — it requires careful planning.

**Have a backup plan.** If the generation phase produces only one approach (everyone does range), adjust the consolidation: "Most of you tried range. That's a good start. Let me show you another approach that a pair in a different class tried…" and present the distance-from-mean approach yourself.

