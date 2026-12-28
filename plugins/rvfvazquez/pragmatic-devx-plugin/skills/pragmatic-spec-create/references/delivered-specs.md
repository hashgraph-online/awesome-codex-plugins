# Delivered Specs

A feature spec exists to build one change. Once that change is built and verified, the spec becomes a record of it and is never edited again. A later change to the same feature is a new spec that names the one it changes.

This applies to feature specs in `docs/specs/` only. The constitution, arch specs, the glossary and the context map describe the system as it is and keep their own update skills.

## Meaning

`Status: Delivered` means that the change this spec describes was built and passed `pragmatic-spec-check`. The status is terminal. A `Delivered` spec is not the current description of the feature. That description is the code, its tests, and the living documents, read together with any change specs (see Reading rule).

## Who writes it

- `pragmatic-spec-build` writes `- **Status**: Delivered` when its own in-build `pragmatic-spec-check` returns PASS, whether on the first run or as the Convergence Loop's converged exit. This includes Light Path specs. The status is committed with any pending Build Log change, or alone, so the code and the status reach the main branch together.
- `pragmatic-reverse-engineer` writes it on a feature spec whose Provenance shows zero items still open, because that spec describes code that already exists.
- No other skill writes it. A standalone `pragmatic-spec-check` stays read-only.

## No writes

No skill edits a `Delivered` spec: not its sections, not its status, not a back-link. The one named exception: `pragmatic-score` may append rows to the `### Scores` table under `## Build Log`, because a grade is evidence about the recorded build, not a change to what the spec says. It never edits earlier rows or anything else. A request to change a `Delivered` spec is answered with a change spec. A check finding on a `Delivered` spec recommends a change spec or a `[code]` fix, never `pragmatic-spec-update`.

## Change spec

A change spec is a normal feature spec created by `pragmatic-spec-create`, with one extra line in §1 Overview:

```
- **Changes**: <slug>[, <slug>…]
```

- Each slug names a `Delivered` spec in `docs/specs/`.
- The proposed slug is `<original-slug>-<short-change>` (for example `report-download-pdf`). It is confirmed like any other slug.
- Its Problem Statement describes the change relative to the delivered behavior. Its acceptance criteria describe the new behavior.
- It describes only the change. A section the change does not touch holds one line, `Unchanged — see <slug>`, naming a slug from the `Changes` line. Use it only where the delivered section still holds word for word: when the change alters the approach, a design step, a breaking-change note or a security entry, write that section. §1, §2 and §7 are always written.
- §7 lists only the criteria that are new or changed, in the template's Given/When/Then … SHALL form. A behavior that stops is a criterion with **SHALL NOT** (for example "Then the system SHALL NOT offer CSV export"), or the spec language's form (`NÃO DEVE`, `NO DEBE`).
- It follows the normal lifecycle and ends in `Delivered` like any other spec.

## Reading rule

Before relying on a `Delivered` spec as a description of current behavior:

1. Search `docs/specs/` for specs whose `Changes` line names it, and follow those specs' own change specs transitively.
2. Where specs in a chain disagree, the most recent one wins. "Most recent" means the later `Created` date, with ties broken by the file's first commit date.
3. When the code disagrees with every spec in the chain, the code wins. Report the gap; do not fix it in a spec.

## The way back

Only a person sets a `Delivered` spec back, by editing `Status` to `Approved` by hand. Skills offer this only for the case where the branch that delivered the spec is not merged yet, for example when a pull request review asks to change a criterion. The person decides whether that is the case. The spec then goes through `pragmatic-spec-build` and its check again, and becomes `Delivered` again on PASS. No skill sets a status backwards.
