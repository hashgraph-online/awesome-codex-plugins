# Direct-mode decisions

Run directly means make progress, not avoid judgment:

- choose the strongest production-quality default;
- make reasonable, reversible decisions on the isolated branch or inside the artifact work target;
- preserve compatibility or include migration and rollback where a breaking change is justified;
- implement and verify the decision;
- record every significant choice, evidence, alternatives, shipped result, and rollback as a
  decision file, then run `ns pages`. The parking lot, `parking-lot.md`, is the table of them.

Stop for the owner only when the action is outside the granted coding-work boundary: publishing,
merging, deploying, deleting production data, exposing secrets, spending money, or changing legal or licensing policy.
A difficult or potentially breaking code change is not automatically outside the
boundary when it is isolated, tested, reviewable, and reversible.

When the owner turned on asking by phone (`askOwner`), the significant choices among these — data
model, public API, behaviour users rely on, and others as costly to undo — are also sent to the
owner as one ping each, as "Asking by phone" in `owner-live.md`, beside this file, says; the default still ships
when nobody answers. Library picks, naming and internal structure never ping. Actions outside the
boundary never ping either: a phone reply cannot authorise them.
