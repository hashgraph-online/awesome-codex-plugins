# An item of a plan or a punch list

Each item is a file of its own in `items/`, beside the `contract.md` and `gates.md` of its plan or shift: its title,
one box, then the item's lines. Never a second checkbox among them: the box under the title is the
item's state, so the gate counts one open item per task. A draft holds the same lines under its
title, with no box.

An item is its title and what the person wants, including what done looks like. The checks every
item must pass belong in the plan's `gates.md`, and what shows the work belongs in its evidence. Done
may be plain words, or a `Done when:` sub-bullet with numbered criteria the receipt answers one by
one.

```text
# 1. <title>.

- [ ] Done

- <what to build, plainly>
- Done when:
  1. <what someone could see or check once it is done>
```

**Writing one.** The number a file's name opens with is its place: write the item as
`items/<NN>-<title>.md`, then run `ns pages`. It names the file, links it to the items around it, the
contract and the home page, and says which file holds no item it can read. An item printed as
`- [ ] **1. <title>.**` with its lines indented under it, as the catalogs and `ns punch-list` print
it, may be pasted whole into such a file; `ns pages` gives it the shape above. To move items, give their
files the numbers of the new order; to drop one, delete its file; then run `ns pages` again, which
closes any gap. The runtime
adds the id, which never changes. A title's own number is yours to keep in step with its place.

**The template in use.** The parts an item takes are the ones the plan item template in use lists
under its `## Parts` heading: the `recommended` entry of the plan-items catalog, which the owner's own
entry at that key replaces. `ns catalog-index --catalog plan-items --resolve recommended` names its
file. The shipped one lists the title and what to build. Write a further part only when that template
lists it, or when the owner asks for it on one item.

**Lines an item may carry.** Nightshift reads each of these when it is there, and an item is complete
without them:

- `Verify:` — the commands or the look that must pass before the item is ticked.
- `Evidence:` — what shows the work to a reviewer at a glance. A file it names is a backtick name in
  the item's evidence folder. `kind: <key>` names an entry of the evidence catalog. check off leaves
  the tick alone, report names a missing file, and block keeps the stop open.
- `Commit:` — the conventional commit subject.
- `Budget:`, `Receipt:`, `Priority:`, `Builder:`, `Review:`, `Reviewing:`, `Review rounds:`, `Review message:`, `Fallback:`,
  `Touches:`, `Repositories:` — as the guides for each say.

Order is dependency order: top to bottom, nothing is built twice.
