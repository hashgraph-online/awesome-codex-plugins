# Reconcile each discovered chapter before the next

For a short report give each fact once, with its evidence and proposed action together. Count headings and questions toward the limit. Cut repeated explanations before evidence.

## The loop

### 1. Extract entities and promises

Extract characters, locations, factions, artifacts, systems and rules from prose. Cite each new fact. Put plausible inferences under questions, never in records or the reverse outline. List promises and reader questions. Check for duplicates in the bible and ledgers. Present candidates and get approval before creation. Preserve spelling. Greek and Cyrillic transliterate. Agree ASCII ids for unsupported scripts.

### 2. Reverse-outline

Above prose, give each scene one line for purpose, POV and location. Include state changes, plants, questions and hints. Create or update `scenes/` records.

### 3. Diff against the bible

- **New** — create approved records.
- **Contradiction** — show chapter and bible evidence. Agree which to change. Never leave both.
- **Enrichment** — deepen existing voice, location or rule in its file.
- **Dangling** — keep promises/questions without plausible payoff open. Flag for the next loop.

### 4. Reconcile

Apply decisions to chapter, scenes, bible, `continuity/state.md` and `plot/timeline.md`. After approval update or create deduplicated records in `continuity/promises/` (`planted`) and `continuity/questions/` (`introduced`) with the source chapter id. For payoffs set `status: paid-off` and `payoff` to the resolution chapter. For answers set `status: answered` and `resolved` to that chapter. Preserve original plant and introduction ids. Verify each affected ledger entry against the chapter before reconciliation ends. Include the notes below. Set the newly drafted chapter and its drafted scenes to `status: draft`. Keep later revision statuses and leave planned scenes at `outline`. Run `story reindex .`, `story wordcount . --write` and `story check .`.

## Post-hoc chapter notes

Put `## Chapter Notes (post-hoc)` above `## Chapter Text` to keep notes and TODOs out of counts and exports. Record discoveries, cuts, unresolved threads and future questions. Read before the next chapter.

Set `mode: discovered`. Outline-first chapters in mixed projects use `mode: outlined` or omit mode. In discovery projects flag missing notes. `story next` and `story doctor` clear the P1 reconciliation reminder on finding the heading. Verify the actual diff and records too.
