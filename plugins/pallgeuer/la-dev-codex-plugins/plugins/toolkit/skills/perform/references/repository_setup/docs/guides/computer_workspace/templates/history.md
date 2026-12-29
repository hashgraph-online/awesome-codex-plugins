# History records and subject indexes

Use these blocks with the [template conventions](README.md#template-conventions). Copy the root guidance verbatim into a new workspace and keep additional local rules in a clearly identified section. Merge deliberate local differences when adopting it in an existing workspace. Create subject directories when they have real records. Possible subjects include workspace, desktop, access, storage, hardware and maintenance.

## history/README.md

```markdown
# History

Use history to find dated decisions, rationale, completed work and actual verification by subject. Current settings belong in their owning topic guides, reproducible machine setup in the installation document, unresolved work in [tasks](../tasks/README.md), and raw captures in [local evidence bundles](../local/README.md).

## Maintain history

- Give each record one subject based on the work it primarily describes. Keep standalone dated notes and long-running topic records in the same subject directory. Put routine review and cleanup completion summaries in recurring maintenance. Put independently useful application or system work in its owning subject and link to it from the maintenance summary.
- Use `YYYY-MM-DD-task-slug.md` for a bounded change, incident, review or milestone with its own outcome. Use the date of the work or its documented milestone. Keep a multi-day result and its closeout together when they are one event.
- Use `topic-slug.md` when readers need to follow related decisions and outcomes across multiple stages. Add dated entries in the order they occurred. When navigation across several dated notes becomes difficult, create a topic record that connects them. Keep independently useful notes as links. Consolidate overlapping material when the combined record preserves dates, rationale, verification limits and original sources.
- Treat the workspace's document size and length thresholds as signals to review. Break a long-running record at a complete entry or a natural phase boundary. Keep `topic-slug.md` as its index and place entries in numbered files such as `topic-slug-01.md` and `topic-slug-02.md`. Reserve final numeric part suffixes such as `-01` for parts of continuing topics. Check all destination paths before moving entries. If a name is occupied, choose a distinct part stem for the series and record it in the index. Preserve existing files and links.
- Append entries that follow the latest event to the latest part. For an older entry, insert it in the part that covers its date. If it falls between parts, use the preceding part. Use the first part for an entry earlier than all existing entries. Update the index's date ranges and keep the existing part filenames. Continue the topic across calendar years.
- Preserve approved scope, consequential decisions, useful failures, actual checks and unresolved limits. Before consolidating or moving a record, map its paths and headings. Repair incoming and outgoing links, including links in controlled external documents. If a required referrer is unavailable or outside the approved edit scope, defer the affected move until the link can be repaired or an explicit compatibility plan preserves it. Preserve immutable Git references and any historical lookup fields that depend on the original path.
- Update the subject index when records change and the root index when populated subjects change. Use a brief coverage or outcome description for each subject and record link. Use a short link from each part back to its topic index. Label each part with its date range or earliest date and link to important entries by heading when it helps readers find results. Follow the [evidence retention rules](../local/README.md#retention-and-completion-review) when recording material that was kept or retired.

When creating a record, use the [dated-note starter](https://github.com/pallgeuer/la-dev-codex-plugins/blob/{{STARTER_REF}}/docs/guides/computer_workspace/templates/history.md#historysubjectdate-task_slugmd) for a bounded outcome or the [continuing-topic starter](https://github.com/pallgeuer/la-dev-codex-plugins/blob/{{STARTER_REF}}/docs/guides/computer_workspace/templates/history.md#historysubjecttopic_slugmd) for work that spans several entries.

## Find a subject

<<Add a relative link to each populated subject's README.md and a short phrase about its coverage. Omit this section until at least one subject has records.>>
```

## history/{{SUBJECT}}/README.md

Substitute the subject name. Keep the sections with entries. List standalone notes newest first and topic records by title. Link a rotated topic to its index.

```markdown
# {{SUBJECT_TITLE}}

<<Describe the historical work covered and link to related subjects if useful.>>

## Topic records

<<List the long-running records with links and short descriptions of their coverage.>>

## Dated notes

<<List bounded decisions or completed work with links and short descriptions of their outcomes.>>
```

## history/{{SUBJECT}}/{{DATE}}-{{TASK_SLUG}}.md

Use for bounded work. Substitute the confirmed title, date and slug. Add the date to the heading when it helps readers distinguish recurring notes.

```markdown
# {{TASK_TITLE}}

<<Record the approved scope, major decisions and rationale, work performed, actual checks with sources and limitations, and the outcome. Link current guidance, open tasks and retained evidence when applicable. State any approved cleanup that actually happened.>>
```

## history/{{SUBJECT}}/{{TOPIC_SLUG}}.md

Use the first block for a topic with a single record file. Use the second block when the topic is split. A part starts with a link back to its topic index and contains the dated entries. Keep the topic introduction in the index and preserve entry headings and dates when moving them.

```markdown
# {{TOPIC_TITLE}}

<<Describe the scope and link its current reference or pending task if applicable.>>

## {{DATE}} {{ENTRY_TITLE}}

<<Record the decision, work, verification, limitations and outcome. Link to related entries or independent dated notes.>>
```

```markdown
# {{TOPIC_TITLE}}

<<Describe the scope and link its current reference or pending task if applicable.>>

## Parts

<<Link the numbered parts in reading order. Give each a date range or earliest date. Link to important entry headings when useful.>>
```
