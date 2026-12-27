# An item of a plan or a punch list

One top-level checkbox per item; all detail as indented plain `-` sub-bullets. Never a nested
checkbox: only the top line is a box, so the gate counts one open item per task. A draft holds the
same lines under its title, with no box and no indentation.

An item is its title and what the person wants, including what done looks like. The checks every
item must pass belong in the plan's `## Gates`, and what shows the work belongs in its evidence. Done
may be plain words, or a `Done when:` sub-bullet with numbered criteria the receipt answers one by
one.

```text
- [ ] **1. <title>.**
  - <what to build, plainly>
  - Done when:
    1. <what someone could see or check once it is done>
```

**The template in use.** The parts an item takes are the ones the plan item template in use lists
under its `## Parts` heading: the `recommended` entry of the plan-items catalog, which the owner's own
entry at that key replaces. `ns catalog-index --catalog plan-items --resolve recommended` names its
file. The shipped one lists the title and what to build. Write a further part only when that template
lists it, or when the owner asks for it on one item.

**Lines an item may carry.** Nightshift reads each of these when it is there, and an item is complete
without them:

- `Verify:` — the commands or the look that must pass before the item is ticked.
- `Evidence:` — what shows the work to a reviewer at a glance. A file it names is a backtick name in
  the item's evidence folder. check off leaves the tick alone, report names a missing file, and
  block keeps the stop open.
- `Commit:` — the conventional commit subject.
- `Budget:`, `Receipt:`, `Builder:`, `Review:`, `Fallback:`, `Touches:`, `Repositories:` — as the
  guides for each say.

Order is dependency order: top to bottom, nothing is built twice.
