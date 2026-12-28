# Interview: what happens after it

Part of the interview skill (`${CLAUDE_PLUGIN_ROOT}/skills/interview/SKILL.md`), in its own file since v0.338.4. The skill's narration rule holds here: never say phase numbers to the user.

## After the Interview: What Happens Next

The interview creates an **L0 Purpose diamond** with no decision recorded yet (it records `state_purpose` once its purpose is stated). Here's the bridge to ongoing work:

### Decision Log Entry (v0.11.1)

Write a decision-log entry for the interview itself. The interview shapes all downstream work — it is the most foundational decision in the project lifecycle. Log entry must include:
**Coordinate with Step 2's minimal entry** (added v0.23.40, hoisted v0.23.41). If Step 2 already wrote `### YYYY-MM-DD - Interview brief: <name>`, EXTEND that entry with the fields below — do NOT write a second, duplicate entry. If Step 2's write was somehow missed (recovery path), write the full entry now.

- **Decision**: "Conducted initial product interview. Established purpose, JTBD, north star, landscape, and classification." (Replaces or extends Step 2's minimal "Conducted 4-question brief" decision text if classic Phase 1-6 depth completed.)
- **Theory**: Sinek (purpose), Christensen (JTBD), Torres (opportunity identification), Wardley (landscape)
- **Evidence**: Summary of key inputs from the user (problem statement, target users, strategic bets) — including the project name and the user's own framing words.
- **Confidence**: The initial diamond confidence (typically 0.2-0.35 for a first interview completing Phase 1-6, higher than brief-only 0.15)
- **Why_not_alternatives**: For initial interview, generally N/A (note any framings the user explicitly considered and rejected).
- **Classification rationale**: Why this project_type and dogfood status were chosen

### Theory Gates Initialization (v0.11.1)

When creating the L0 diamond in `active.yml`, initialize `theory_gates_status` with ALL applicable gates for the diamond's scale. Use the Quick Reference table in `${CLAUDE_PLUGIN_ROOT}/engine/theory-gates.md#quick-reference-gates-per-scale-for-theory_gates_status-initialization`:

| Scale | Gates to Initialize |
|-------|-------------------|
| L0 | evidence, cynefin, bias, bvssh, corrections |
| L1 | evidence, four_risks, jtbd, cynefin, bias, bvssh, corrections, **landscape, capacity** |
| L2 | evidence, four_risks, jtbd, cynefin, bias, privacy, bvssh, service_quality, corrections |
| L3 | evidence, four_risks, jtbd, cynefin, bias, security, privacy, bvssh, service_quality, delivery_metrics, corrections, regulatory |
| L4 | evidence, four_risks, cynefin, bias, security, privacy, bvssh, service_quality, delivery_metrics, corrections, regulatory |
| L5 | evidence, cynefin, bias, security, privacy, bvssh, service_quality, corrections, regulatory |

Set each to `pending`. Example for L0:
```yaml
theory_gates_status:
  evidence: pending
  cynefin: pending
  bias: pending
  bvssh: pending
  corrections: pending
```

1. **Tell the user**: "Interview complete. I've created your L0 Purpose diamond and populated the initial canvas files."
2. **Render the journey map**: Follow `${CLAUDE_PLUGIN_ROOT}/engine/wayfinding.md` to render the "You Are Here" map. Use the post-interview intro: "Welcome to your product journey. Here's the map:" This is the user's first view of the full L0→L5 structure — it builds the mental model they'll carry forward.
3. **Suggest next step**: "Run `/mycelium:diamond-assess` to see your starting state and what to work on next."
4. **The typical flow from here**:
   - `/mycelium:diamond-progress` to record the L0's decision: `state_purpose` once its purpose is grounded, and `review` later if the purpose drifts (phases were retired in 0.306.0)
   - Each scale opens on what its parent has established (`engine/diamond-rules.md`, Entry locks): L1 on the purpose this interview states, L2 on a strategy (an L1 diamond, a North Star, the landscape) and a desired outcome derived from it, L3 on a target opportunity with evidence worked in an L2 diamond, L4 on an L3 at medium confidence. No scale is skipped, solo_hobby included: a small strategy is still a strategy (v0.247.0)
   - L1 spawns L2 (Opportunity) when the desired outcome is set
   - Each progression runs theory gates automatically

**Do NOT leave the user without a clear next action.** Always end the interview with a specific recommendation.

### Handoff to Delivery (Preventing the Process Cliff)

**CRITICAL**: After the interview, Mycelium must stay present — but lightweight. The process cliff (corrections.md, 2026-04-30) happens when the agent drops all framework structure after /mycelium:interview and becomes a raw implementation co-pilot.

If the user immediately wants to build something after the interview:

1. **Build the chain to the first L3, in the smallest steps, then open it.** Don't ask whether to track the work — do it. The brief leaves a purpose; going deeper may also have left a North Star, a landscape or constraints. Read the canvas first and ask only for what is missing. An L3 opens only on what its parents have established (`engine/diamond-rules.md`, Entry locks, v0.245.0; a parent diamond at every rung since v0.247.0): **(0) the strategy first**, each piece ASKED of the user, never inferred: the North Star they steer by (`north-star.yml` `metric`), the landscape they are choosing against, at least the alternatives people use today (`landscape.yml` `components`; `/mycelium:wardley-map` for more), and the where-to-play decision, recorded as an **L1 diamond** with `object_ref` naming it; **(a)** the desired outcome, derived from that strategy — who to reach, doing what — ASKED of the user in one question, never inferred from the brief (the rule above against writing `opportunities.yml` from the brief alone still holds), and written as an entry in `opportunities.yml` `desired_outcomes`: an `id`, the outcome in one line as `metric` (a learning goal is enough, Torres p46), the North Star it serves as `north_star_input_ref`, and the L1 that set it as `set_by`; **(b)** the opportunity the first build serves, with that outcome's id in `rolls_up_to` and the evidence the user already has and where it came from (`provenance.evidence_type` and `evidence_sources`: their own experience is one stakeholder's view, so write it down as `speculation` with `source_classes: [internal_stakeholder]`; it counts, at the lowest weight, and does not open the door by itself. At least one other person's account does, from a conversation held on purpose, as `anecdotal`. If there is none yet, that conversation is the next step: offer `/mycelium:user-interview` for the questions. A source the user never gave must not be written); **(b2)** an **L2 diamond** on that outcome (`object_ref` the outcome's id, `parent` the L1), with the opportunity the user chose as its `target` (`{opportunity, chosen_on, compared, why}`); **(c)** the L3 with `object_ref` naming that opportunity, `parent` the L2, confidence 0.15. Every diamond is born with no decision recorded. `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/scale_locks.py" --can-open L3 --object-ref <opp-id>` says what is still missing. **Then the decisions follow the work (phases were retired in 0.306.0):** initialise the L3's `theory_gates_status` with the L3 gate set, not the L0 one. Before the first source file, record `set_target`, then `start_experiment` and `commit_to_build` together, through `/mycelium:diamond-progress`, which names the lightest test first and runs each decision's gates, Privacy backed by a real `/mycelium:privacy-check`. Before anything meets real people, a pilot included, write the exposure record and record `release` (Security backed by a real `/mycelium:threat-model`, Privacy, Service Quality). Say plainly why: building before the opportunity has any evidence is building the wrong thing fast. **Enforced:** the discovery gate refuses new source files until an L3, L4 or L5 whose chain holds has committed to build (`start_experiment` and `commit_to_build` recorded, Four Risks and Privacy passed), and the scale-lock gate refuses the L3 itself before its parents are ready. An end-to-end dogfood run had the old one-line rule in context and shipped a whole release under an L0 in discover.
2. **State the next checkpoint plainly**: "I'll run a quick service check and security scan before we call this done — you won't need to do anything extra."
3. **Run gates inline**, not as separate skill invocations. Instead of "/mycelium:service-check" as a formal step, weave the Downe principles check into the delivery review naturally. Security and Privacy are the exception: item 1 backs them with a real `/mycelium:threat-model` and `/mycelium:privacy-check`, because the scale-lock gate reads the threat model and the privacy assessment from the canvas.
4. **Keep canvas updated silently**. As delivery decisions are made, update `gist.yml` and `opportunities.yml` without ceremony.
5. **At delivery completion**, run the DoD checklist from `/mycelium:diamond-progress` — but present results conversationally, not as a bureaucratic gate.

The goal: the user shouldn't notice the framework is running, but the decision log should show it was.

*Source: Hoskins transcript (2026-04-25) — process abandoned for 75% of session after /mycelium:interview. Böckeler (inferential guidance that's too heavy gets ignored). Smart (BVSSH Sooner — process overhead that slows delivery without adding value is waste). Corrections.md: "Process cliff after onboarding."*
