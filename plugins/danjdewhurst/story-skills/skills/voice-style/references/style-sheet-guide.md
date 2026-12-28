# Style Sheet Guide

`style-sheet.md` sits in the project root next to `story.md`. It is
optional; `story validate` checks it when present and `story prose` reads
it.

Restore a missing sheet from this template or `story init '<title>' --dir . --force` (missing files only). For `samples` use relative paths to an earlier book or author-approved chapters only. Listed chapters are excluded from comparison. Never include unapproved agent prose.

## Frontmatter

```yaml
---
type: style-sheet
dialect: british
preferred:
  - use: toward
    avoid: towards
  - use: OK
    avoid: okay
watch-words:
  - almost
  - a beat of silence
allow-words:
  - quietly
---
```

- Require `type: style-sheet`. Use `dialect: british`, `american` or `unspecified` (including non-English). The first two check common pairs and inflections such as colour/color but omit -ise/-ize.
- One `preferred` entry per avoided variant. Use distinct nonempty `use` and `avoid`. Naming either word overrides a built-in pair. Include regional choices. No inline lists.
- `watch-words` accepts phrases. Matches ignore case and use letter boundaries, so compounds and possessives count.
- `allow-words` silences filters, -ly adverbs, echoes, said-bookisms and dialect pairs.
- Only on request use `add-words` to extend a language pack or activate an absent list. `replace-words` discards that list first. One entry per line, e.g. `- said-bookisms: rugió, bufó` or `- filter-words: []`. See Word lists in `docs/project-format.md`. Check validation warnings for unknown names.

## Sections

Record only what the samples or approved context establish. Quote the exact form. Never infer what a name means or expand an unexplained term. Ask about inconsistent usage.

- **Voice** — distance, rhythm, register and exclusions. Quote two or three representative sentences.
- **Spelling And Usage** — dialect, rationale, exceptions and preferences (*all right*, *OK*).
- **Capitalisation** — ranks, institutions, deities, regions and invented terms. Add terms via worldbuilding and `story add term`. Then run `story reindex .`, `story wordcount . --write` and `story check .`.
- **Hyphenation And Compounds** — settled forms and conditions (*well-known* before a noun).
- **Numbers, Dates, And Time** — numeral threshold, dates, calendars and clock.
- **Dialogue And Punctuation** — quotes, dash spacing, ellipses, italics, tags and one tagged example. For unresolved local choices use the relevant row in `../../line-editing/references/language-conventions.md`.
- **Character Voices** — link each POV and major speaker to the authoritative profile, e.g. `- **[Sera Voss](characters/sera-voss.md)** — direct, clipped under stress.`
- **Watch List** — rationale and rule per item, e.g. once per scene.

## Extracting a voice from sample prose

Read at least 1,000 words. Flag smaller samples as provisional. Cite evidence for emotional distance, sentence and paragraph patterns, vocabulary, contractions, profanity, era, forms of address, politeness, metaphor domains and absences. For sentence lengths and spread, feed the supplied sample to `story prose -` via private file redirection as for proposals. Without CLI check it manually. Separate decisions from proposals. Show Voice for approval before further drafts.
