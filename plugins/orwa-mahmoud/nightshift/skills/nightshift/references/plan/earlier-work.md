# What earlier work decided, tried and rejected

Read this before you propose the first approach for a question, and again when the discussion opens a new one.
The project's records may hold the answer, or the reason an obvious answer failed.

## Find it

Take the few words that name the question: the feature, the part of the code, the library, and what the owner
calls it. Search for them, ignoring case, and read only what the search finds. Never read the archive whole.

Look in this order, and stop when the question is covered:

1. **The condensed history**, when the project has one: the `## Condensed history` section of
   `history-index.md` at the top of the archive (`ns path archive` prints the folder). Each subject there gives
   what holds now, why, and what it replaced. Open a subject's `Detail:` file, `history/<subject>.md`, only
   when the subject touches the question; it holds the rejected options with their reasons.
2. **The decisions**: `$NS/decisions.md` lists every decision of the project with its shift and its state. Open the
   ones whose title touches the question. An answer the owner wrote counts for more than the default beside it.
3. **The shifts**, live and filed: `shifts/*/` and the shift folders of the archive, also one level deeper. In each, search
   - `receipts/*.md`, under "Tried and rejected" and "Not verified";
   - `discussion.md` and `decisions/*.md`, the lines `Decided:` and `Rejected:`;
   - `inbox/snag-log.md`, `inbox/snags/` and `inbox/decisions/`;
   - `items/*.md` and `contract.md`, or the one `punch-list.md` of an older record.
4. **The other plans** under `plans/`, their `discussion.md` and `decisions/`, for the same question still open.

A subject that says its records were removed, in its `Removed:` line, is all there is: use it as it stands.

A page of the repository that opens by saying it is copied from Nightshift, such as `docs/decisions.md`, is no record.
Never take a decision from it: read the record here, and when there is none, ask the person it names.

## Say what you found

Before the options, tell the owner in a line or two what the records hold: what was decided or tried, in which
shift and when, and the reason, with the file. When they hold nothing on the question, one line says so.

Then use it:

- **A decision in force** stands. Build the options on it, or say plainly that you propose to change it and why.
- **A rejected approach** is not proposed as if it were new. Name the attempt and its reason first. Propose it again
  only when you can say what has changed: the reason no longer holds, was weak, or depended on something that is
  gone. The record's own mark helps, open, conditional or closed; with no mark, judge the reason.
- **Something not verified** is a question to settle in this plan, never a fact.
- **Records that disagree**: the newer one holds, unless the owner says otherwise. Show both.

A record is evidence, not permission: what the owner allowed for one shift is not allowed for this plan. When the
code no longer matches what a record says, the code is what is true now; say that too.

Write what counted into the plan's discussion, as `Decided:` or `Rejected:` with a link to the record, so the next
plan finds it in one step.
