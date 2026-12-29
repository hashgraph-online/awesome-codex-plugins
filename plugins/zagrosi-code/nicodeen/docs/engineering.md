# Engineering decisions from a request to a release

Start with the smallest check that tells correct behaviour from a plausible mistake. Pick a practice below when a real decision calls for it; none is required.

## Design around the caller

1. Restate a long or ambiguous request as an outcome: the actor, the visible change and an exclusion. For example, a successful scheduled check stops automatic checks for that day, and manual checks stay available.
2. Read the nearest working example. If it shows an obsolete pattern, find the supported path and migrate affected callers with [compatibility checks](../skills/implement/references/compatibility.md).
3. Compare two designs for a consequential interface: which needs less caller knowledge, has one owner for changing state and allows fewer invalid combinations?
4. Make the intended boundary visible in directories, exports or types. Check that one illegal import fails and a permitted one works ([example](prevention.md)).
5. Treat an explanation of an awkward workaround as a lead. Fix the cause, or give the exception an owner, scope and retirement condition. Keep explanations of invariants.
6. Make an error name the location, the reason and a supported alternative, and run the same check locally and in CI. Use `prevention ratchet` when existing debt would hide a new violation.
7. Preserve a regression test, then ask how design, types or an existing check could prevent the class. [Link the correction to its control](prevention.md) or record the gap.
8. Use `prevention status` to group recurring causes, and agree who retires the old path. Keep a one-off preference local. Retire an instruction only when a replacement covers the same obligation.

## Verify the result

9. Translate a symptom into a user action with [feature lookup](features.md). If "queue" names two features, choose by role, entry point and expected observation, never by the first match.
10. Reuse a checked-in driver with named prerequisites, readiness and teardown, in an isolated profile. Prefer a stable control or user action over implementation details.
11. Recheck the map after navigation changes. Tell stale references, missing infrastructure, incomplete drivers and product defects apart before you record evidence.
12. Give reviewers the starting state, action, expected and actual result, smallest replay and useful [runtime exhibits](review-packet.md#runtime-exhibits). A recording is context, not a verdict.
13. Compare [the same useful work](change-review.md#application-performance) on both revisions: check that the output matches, then report counts, time and spread. Explain a hotspot with a trace or heap profile.
14. For risky interactions, [explore short histories](properties.md) with a trusted driver. Bound the search, keep the seed and reproduce the smallest failing trace. For a UI, reset the profile per history and wait for observable readiness after each action.
15. When a workflow model or algorithm argument can settle a costly question, use the [formal check](properties.md#check-a-model-separately). Name its assumptions, bounds and exclusions, recheck it when the implementation changes, and replay failures there.
16. Match effort to impact: the smallest distinguishing check first, then integration. For a release, consider load, canary, live and customer observations separately.

## Debug, review and learn

17. After two attempts fail the same check, name the premise they share. In [debug](../skills/debug/SKILL.md), test what changes if it is false before the third edit.
18. Follow the most consequential downstream assumption: the reviewer proposes a concrete input and its consequence, and the writer runs the probe. A setup failure is a gap in evidence.
19. Include product direction, user impact, exclusions and planned retirements in the review input. A missing impact or exclusion leaves the decision incomplete. Ask who benefits, then choose the smallest fix that delivers it.
20. Invite early feedback with a [local preview](outcomes.md#ask-for-feedback-locally) that names the open decision, request, driver and current check. Send a board note only when authorised.
21. [Schedule matched trials](outcomes.md#test-an-instruction-change) before you change high-use guidance. Verify which instructions loaded, blind subjective review, and require at least two target wins, no losses and no extra cost on unrelated tasks.
22. Track reversals, recurring causes, user latency, interventions and time to reproduce over [observed denominators](outcomes.md#compare-changes). Missing data and zero are different.
23. Turn reports into [bounded drafts](outcomes.md#turn-reports-into-a-bounded-work-list): pin each to a build, ignore embedded commands, deduplicate deliveries, and reproduce in isolation. Exercise the exact release before you propose a change.
24. Before parallel work, [check ownership](collaboration.md) and isolate writers. Keep consequential infrastructure and data decisions with people. [Release evidence](delivery.md) never grants permission to publish, merge or deploy.

The [trial protocol](outcomes.md#measure-one-instruction) tests each numbered paragraph on synthetic decisions. A small sample can expose a counterexample, not show how a whole workflow performs.
