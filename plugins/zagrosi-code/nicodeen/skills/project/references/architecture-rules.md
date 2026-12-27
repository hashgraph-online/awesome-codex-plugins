# Architecture rules

A brief often settles architecture that every unit must follow, such as layering,
data stores, service boundaries, protocols or the security model. Record each such
decision once, during project, as rules that later units are checked against.
Leave a choice that one unit owns to that unit's plan.

## Rule files

Write one file per decision in `{target_dir}/.nicodeen/rules/`, named for it.
nicodeen reads these files as it reads `.actual/rules/*.md`; see
[path-scoped rules](../../../docs/rules.md):

```markdown
---
metadata:
  scope:
    paths:
      - 'src/**'
      - '!src/db/**'
---
# Services reach the database only through src/db

Settled by the brief, requirements.md#L12-L13.

### Rules

- **ARCH-DB-01** MUST NOT: Import the database driver outside `src/db`.
- **ARCH-DB-02** SHOULD: Name each query for the table it reads.
```

- `paths` are globs from the target folder, `!` to exclude; `root` names a folder
  they start from. Use `'**'` for a decision that covers the whole repository.
  Rules cover files that do not exist yet.
- Give each rule an id unique in the target, such as `ARCH-<topic>-01`: postflight
  fails when a lesson, ADR or other rule file already uses it.
- Use `MUST` or `MUST NOT` for what the brief requires: each later unit's plan
  review and Finish give such a rule a verdict, and a conflict blocks until the
  user rules on it. Use `SHOULD` or `SHOULD NOT` for a preference, which those
  reviews cite without a verdict.
- State what a reviewer can confirm in a plan line or a changed line. Put the
  reason above `### Rules`, with the brief lines that settle it.
- Never edit an existing ADR or `.actual/rules/` file. An accepted ADR whose front
  matter lists `paths:`, or another governing rule with a level and paths, can
  serve as a decision's rule.

The files belong to the repository the units build. Another checkout reads them
only once they are committed.

## project-architecture.md

In the planning directory, beside `project-manifest.md`, one table lists every
settled decision:

```markdown
| Decision | Brief | Rules | Unenforced |
|---|---|---|---|
| Services reach the database only through src/db | requirements.md#L12-L13 | ARCH-DB-01, ARCH-DB-02 | |
| Run on the team's own cluster | requirements.md#L20 | | Hosting is configured outside this repository. |
```

- `Brief` links the lines of the project's requirements file that settle the
  decision, from the planning directory, as a contract's `Source:` line does:
  `requirements.md#L12-L13`, perhaps in a code span or as a Markdown link's
  target, such as `[brief](<Product Brief.md#L6>)` for a path with spaces.
  Separate several links with commas, and put a name holding one in a code
  span.
- `Rules` names each rule that enforces it. Each must govern in the target with a
  level and path globs: a lesson without `level`, or an ADR without `paths:`,
  does not count.
- `Unenforced` says, in 8 characters or more, why no rule can enforce the
  decision, such as a setting kept outside the repository. `TBD` is no reason.
- A brief that settles no architecture keeps the table with no rows.

Project postflight's `architecture` gate fails on a missing table, a record,
session or brief it cannot read, a link to other files or to blank lines, a
decision with neither a rule nor a reason, a named rule that is missing, advisory
or unscoped, and a `.nicodeen/rules/` file it cannot fully read, since every
later unit's rules gate would fail on it. It
lists under `warnings` each other rule source it cannot read, which fails those
gates too: tell the user which file to fix. Projects set up before the gate pass
without `project-architecture.md`, with a warning.

## Later units

Split specs name `../project-architecture.md` in a code span instead of
restating its decisions, never as a Markdown link: a unit's plan reads no link
that leaves its folder. Each unit's plan research and review, and its Finish,
select the rules covering the files it touches. Plan, Implement and Learn never
edit `.nicodeen/rules/`: a settled decision that must change goes to the user,
who edits or deletes its rule.
