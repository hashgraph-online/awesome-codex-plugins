# Interview: going deeper

Part of the interview skill (`${CLAUDE_PLUGIN_ROOT}/skills/interview/SKILL.md`), in its own file since v0.338.4. The skill's narration rule holds here: never say phase numbers to the user. Every answer is a stakeholder's belief: tag it `source_class: internal_stakeholder`, `validated: false`.

### Go Deeper Sub-Routing

When user picks "Go deeper," ask:

"How deep?
- Light  (~10 min)  — landscape sketch only
- Medium (~25 min)  — landscape + north star + classification
- Full   (~45 min)  — also the job in depth, constraints, current state, ethical bounds

Or pick specific topics: the job and what people use or pay for today, north star, landscape, constraints, classification, current state, ethical bounds.

Based on your brief, I'd suggest [recommendation per heuristic table below]."

**Heuristic table** for informed depth recommendations (re-read brief content, match, propose):

| Brief signal | Recommend phase(s) | Why |
|---|---|---|
| Q3 names a **value** risk about money or choice (will people pay for it, will they choose it over what they use now) | Phase 2 deeper JTBD (the job, and what they pay or use for it today) | This is value, not viability: Cagan puts "whether customers will buy it or users will choose to use it" under value risk. It is tested by what people do when offered it at a price (a priced offer, a real checkout), not by a market scan. If the person would rather test than go deeper, menu option 1 (`/mycelium:assumption-test`) designs that test |
| Q3 names a **viability** risk (unit economics, cost to serve, legal or ethical limits on the business) | Phase 4 Landscape | Viability is whether the business can carry it: `engine/theory-gates.md` defines it as alignment with the business model, legal and ethical constraints. That needs market evidence |
| Q3 names a **feasibility** risk (can we build, performance, scale) | Phase 3 North Star + leading indicators | Feasibility needs measurable proof points |
| Q3 names a **usability** risk (will people figure it out) | Phase 2 deeper JTBD (emotional/social) + Phase 5b constraints | Usability is downstream of full job context |
| Q3 names a **value** risk (does anyone want this) | Phase 2 deeper JTBD + Phase 5c "anything I missed" | Value is the JTBD core question |
| Q1+Q2 user/cohort is vague | Phase 2 deeper JTBD (specific persona) | Can't proceed without a sharper user |
| Brief mentions regulated / public-sector / health | Phase 5b constraints + suggest `/mycelium:regulatory-review` | Constraint surfacing is load-bearing |
| Brief mentions team, decisions, hiring, org dynamics | Phase 5 current state | Org context shapes solution space |
| Brief mentions "first," "novel," "no one has done this" | Phase 4 Landscape (Wardley genesis lens) + suggest `/mycelium:cynefin-classify` | Greenfield needs strategic frame |
| No strong signal (default) | Phase 1 ethical bounds + Phase 4 Landscape | Safe minimum that always adds value |

Run only the recommended phases unless user asks for more. Use the question sets below, and `${CLAUDE_PLUGIN_ROOT}/skills/interview/classification.md` for classification, as the source for actual question text and canvas writes. Sprint-mode shape (compressed Phase 1+2, deferred 3-5c) is preserved as a possible Light/Medium configuration if user asks for the abbreviated form.

*Source for path-selection mechanism: Hoskins friction log (2026-04-25) — original Phase 0 path selector now relocated as informed sub-routing within Go deeper. Hoskins receipts case attribution preserved. Horthy (instruction budget overflow). Corrections.md: "Interview ceremony too long for sprints."*

### Phase 1: Purpose & Vision
1. Ask: "What problem does this product/organization solve? Who suffers without it?"
2. Ask: "What does success look like in 3 years? What would change in the world?"
3. Ask: "What will you never do, even if it would be profitable?" (ethical boundaries)
4. Synthesize into a purpose statement. Validate with the user.

### Phase 2: Users & Jobs
5. Ask: "Who are your primary users? Describe a specific person."
6. Ask: "What are they trying to accomplish? What job are they hiring your product to do?"
7. Map JTBD (functional, emotional, social) per user type.
8. Ask: "What workarounds do they currently use?"

### Phase 3: North Star & Metrics
9. Ask: "What is the single metric that best indicates you're fulfilling your purpose?"
10. Ask: "What leading indicators predict movement in that metric?"
11. Construct a north star framework: metric + input metrics.

### Phase 4: Landscape & Strategy
12. Ask: "Who else solves this problem? How are you different?"
13. Ask: "What are you betting on strategically right now?"
14. Ask: "What is your biggest uncertainty or risk?"
15. Sketch initial Wardley map positioning if sufficient context exists.

### Phase 5: Current State
16. Ask: "What has been tried and failed? What did you learn?"
17. Ask: "What's the team structure? How do decisions get made?"
18. Ask: "What are the immediate priorities?"

### Phase 5b: Constraints (Brown)

Surface the constraints that will shape solution space. These are often the most critical missing context during handovers.

19. Ask: "What can't change? Any legacy systems, platform limitations, or technical choices that are locked in?"
20. Ask: "Who has to approve what? What are the decision-making boundaries and political dynamics?"
21. Ask: "What rules apply? Regulatory requirements, compliance obligations, SLAs, data handling restrictions?"

Store constraints in `purpose.yml` under a `constraints` section:

```yaml
constraints:
  technical:
    - description: "..."
      source_class: internal_stakeholder
  political:
    - description: "..."
      source_class: internal_stakeholder
  regulatory:
    - description: "..."
      source_class: internal_stakeholder
```

These feed directly into Cagan's feasibility and viability risk assessments at L3. Tag all constraint entries as `internal_stakeholder` — they are the stakeholder's understanding of constraints, which may be incomplete or outdated.

*Source: Brown (three lines of questioning: domain/audience/constraints), Cagan (feasibility/viability risks).*

### Phase 5c: Closing

22. Ask: "Is there anything important that I didn't ask about?"

This catch-all question surfaces what the stakeholder considers most important but wasn't covered by the structured phases. Log the answer with high priority for follow-up — unprompted disclosures tend to be the most revealing.

*Source: Brown (EightShapes), NNGroup (stakeholder interview best practices).*
