# Split Spec

Name the source and owned `REQ-*` IDs. State outcome/acceptance, scope/non-goals,
dependencies, owned contracts, verification, and material risks/assumptions/rollback.
Log this split's triaged choices under `## Decisions` as a
[decision log](../../nicodeen/references/elicitation.md#log).
Copy these manifest declarations exactly:

```text
Dependencies: <split IDs or none>
Boundary: <exact Owns/boundary cell>
```

Link shared facts inside the split's folder, and name the project's
`../project-architecture.md` in a code span, never a link out of the folder;
omit background, sibling prose, and implementation design.
