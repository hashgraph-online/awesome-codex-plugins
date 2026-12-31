# Canonical Plan

Every depth uses compact artifacts. Preserve the source spec; the plan, index or section is never its own
source.

## One section

Put this metadata in `sections/index.md`, beside its config/manifest blocks:

```markdown
<!-- NICODEEN_META
{"artifact_type":"compact_plan","depth_mode":"lean","source":"spec.md"}
END_NICODEEN_META -->
```

Use actual depth and planning-directory-relative source. The single manifest section is the canonical plan, with
the compact contract from [section format](section-format.md). Evidence, decisions, risks, test mapping, and
review live there once; no duplicate `codex-plan.md` or review file.

Setup creates one example section, not a decomposition: rename or split it as the task needs. Never overwrite an
admitted tree.

## Multiple sections

Move the shared contract, review, evidence and the same `compact_plan` metadata to `codex-plan.md`, and remove
it from the index. It also needs an `## Owned files` heading that lists the paths. Sections own local deltas and
link exact IDs/anchors. Sequence shared-file changes.

Older physical artifacts still work. Detached frozen mode requires a physical `codex-plan.md` or
`claude-plan.md` with separate review artifacts and rejects `compact_plan` metadata: choose the
[detached authoring route](detached-plan-format.md) before writing or freezing.

Preserve explicit source `REQ-*` IDs. When the source has none, define IDs in the canonical `## Contract`,
linking each to the unchanged brief's lines. Links use paths relative to the planning directory and must cover
visible source content; comments and fenced example IDs do not declare requirements. Omit repeated background,
production implementations, and placeholders.

### Share a Markdown contract across plans

Link it with ordinary relative Markdown links and anchors, and list each document outside the planning
directory, those its links reach included, by its exact repository-relative path in the compact plan's
`NICODEEN_META` object (Forge-era plans: `FORGE_META`):

```json
{"artifact_type":"compact_plan","depth_mode":"lean","source":"spec.md","shared_documents":["docs/decisions/import-rules.md"]}
```

A section at `plans/import/sections/section-01-import.md` can then link to
`../../../docs/decisions/import-rules.md#validation`. Linked headings enter the context and verification
snapshot. Shared paths are regular files in the same Git checkout, and team preparation copies their committed
bytes. Detached physical plans stay self-contained.
