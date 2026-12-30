# Interview: how confidence is added up

Part of the interview skill (`${CLAUDE_PLUGIN_ROOT}/skills/interview/SKILL.md`), in its own file since v0.338.4.

## Confidence-math: canvas-density-emergent (partial — depth additions still pending)

**Partial graduation 2026-05-13** (per opp-004, upstream opportunities.yml): the brief-only `confidence: 0.15` value IS canvas-density-emergent per the formula below — it is no longer a hardcoded floor in framing. Brief-only state populates purpose (+0.05) + JTBD functional (+0.05) + workarounds (+0.025) = 0.125, rounds to 0.15. What remains deferred is depth-menu additions (which still need explicit increments per skill invoked) and the classic Phase 1-6 paths (which still write path-parameterized confidence rather than calculating from final canvas state).

**Each populated dimension contributes an increment.** The table sets the starting number this skill writes. No code computes confidence from it, and from the first gate on confidence is a judgement (`${CLAUDE_PLUGIN_ROOT}/engine/confidence-thresholds.yml`, `scoring`; `/mycelium:diamond-progress` step 3), so do not present a later number as calculated:

| Canvas dimension populated | Increment |
|---|---|
| Purpose statement | +0.05 |
| JTBD functional | +0.05 |
| Workarounds named | +0.025 |
| JTBD emotional | +0.025 |
| JTBD social | +0.025 |
| North star metric | +0.025 |
| Landscape sketched | +0.025 |
| Any constraints | +0.025 |
| Ethical bounds | +0.025 |
| product_type set | +0.025 |
| project_type set | +0.025 |
| Cynefin domain set | +0.025 |

Brief-only state populates purpose + JTBD functional + workarounds = 0.125, round to 0.15. Brief + Phase 4 landscape: 0.175. Brief + full depth: ~0.30-0.35. The aim is that equivalent canvas state from any path produces equivalent confidence; the classic paths do not do that yet (status below).

**Partial graduation status (2026-05-13)**:
- ✓ Brief-only flow: value 0.15 is formula-correct AND framed as such in the inline comment + user-facing post-write line.
- ☐ Depth-menu writes: still need explicit increment calls per skill invoked (assumption-test, regulatory-review, go-deeper paths).
- ☐ Classic Phase 1-6 paths: still write path-parameterized confidence (0.2-0.35) rather than computing from final canvas density.
- ☐ /mycelium:diamond-assess: still reads written value rather than computing from canvas density.

**Trigger fired 2026-05-13**: first user (private first-run observation, generic-framed in opp-004) queried the 0.15 floor as feeling low after providing real interview data. Brief-only framing fix shipped; remaining depth+classic+assess work bundled into the next confidence-related cleanup cycle.
