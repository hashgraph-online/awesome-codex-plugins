# Document templates

The program writes the headers, the block titles and the final identifiers. You write the content. Use `N1`, `N2`… for new items in any field; the program replaces those references with the final identifiers.

The message contains only what you need to see from documents 4, 5 and 6. The `decisions` block has only the decisions in force, with the full text and without the control data. The `completed_work` block has only the completed work of this conversation. The `pending_items` block has only the open pending items, without the status and the range. In a large folder, the lists can be partial, with the items moved most recently, and a line before the `decisions` block says so. The items that do not appear remain valid in the documents and can be cited by their identifier.

Cite only messages from the new segment or before it and items that exist in the folder. Use `N1`, `N2`… for new items in this response. To discuss what comes after the new segment, write without an identifier.

Count the words of each sentence before you answer. Each sentence has at most 25 words, counting the description of the cited items, and each paragraph has at most 4 sentences. A sentence that cites 2 or more items becomes 2 or more sentences. The list of sources goes after the period of the paragraph's last sentence.

## Document 3, simplified conversation

The `simplified_conversation` field is the body of 1 block. It starts with the subject line, which appears only once, and continues with short paragraphs. Each paragraph ends with the source messages in parentheses, separated by commas. That list has only messages (`M…`), without item identifiers. A range uses the form `M3-e4bad083 to M7-e4bad083`.

```markdown
**Subject: failure of the automatic record.**

The automatic record failed before compaction. The program rejected 2 quotes that were not identical in the conversation. (M1-e4bad083)
```

When the segment has nothing relevant, return `nothing_relevant` equal to `true` and leave `simplified_conversation` empty.

## Documents 4, 5 and 6, items

Each item of `new_items` has `kind` (`D` decision, `F` completed work, `PD` pending item), `text` (1 or 2 sentences), `source` (messages of the new segment or existing items), `status` and, only in pending items, `recommendation` and `depends_on`. Completed work is any delivery finished in the conversation: code, configuration, document or process.

Allowed statuses:

| Type | Statuses |
| --- | --- |
| D, decisions | `in force`, `replaced by <ID>`, `revoked in <M-ID>` |
| F, completed work | `done`, `replaced by <ID>`, `undone in <M-ID>` |
| PD, pending items | `open`, `closed in <M-ID> (<short reason>)` |

How the program writes an item:

```markdown
### PD1-e4bad083
Write the spec of the 7-document model.

- Recommendation: write it with the spec skill.
- Depends on: Jonathan saying he is comfortable with the model.
- Source: M66-e4bad083
- Status: closed in M80-e4bad083 (the owner authorized the spec)
- Run range: M56-e4bad083 to M80-e4bad083
```

Before creating a decision, look in the `decisions` block for a decision with the same meaning. If it exists, cite the existing one and do not create another. With a partial list, if the new segment cites by identifier a decision that is not in the block, use that identifier. If the new decision changes an existing one, create the new one and mark the old one as `replaced by N<n>` in `changes`.

To change the status of an item that already exists, including one from another conversation of the same folder, use `changes`, with the identifier, the new status and the source. The source of a new item or a change is a message from the new segment or an existing item, never a message from an earlier segment.

## Document 7, handoff

The 9 keys of the `handoff` field become the 9 sections, in this order: Goal; Topics and current state; Next step; Decisions and authorizations in force; Constraints in force; Findings and discarded approaches; Pending items and commitments; Gaps; How to resume. Write each section in short paragraphs, of up to 4 sentences, each with the source messages in parentheses. The handoff is rewritten in full on every run: include what still holds from the previous handoff.

The handoff must explain itself, without opening documents 4, 5 and 6. In the text, every cited item comes with a short description, of up to 8 words, for example `PD24-b2b21be3 (check whether the Mac load breaks timing tests)`. Do not cite an item by its identifier alone. The list of sources at the end of each paragraph keeps only the identifiers.

```markdown
The next step is to run the timing tests on the Mac. They answer PD24-b2b21be3 (check whether the Mac load breaks timing tests). (M80-e4bad083, M82-e4bad083)
```

## Summary

The `summary` field has up to 80 characters. It becomes the "Subject" line of the handoff and the "Subject" column of the folder index.
