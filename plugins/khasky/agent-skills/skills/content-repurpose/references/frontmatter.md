# Frontmatter - the keys of each post file

Phase 8 detail. Read it once the three bodies are written.

Each file begins with exactly these keys, in this order, and no other:

```yaml
---
platforms: [<slug>, <slug>]
title: "<this form's title>"
voice: first-person | first-person-plural | third-person-neutral | profile: <path> | style-guide: <path>
creativity: <1-10>
model: "<the model identifier the runtime reports>"
links: [https://...]
hashtags: [TagOne, TagTwo]
---
```

Phase 10 adds one optional key, `attachments`, after `hashtags`. One blank line follows the closing `---`.

- **`platforms`** is the form's group from `references/forms.md`, narrowed by `--platforms`, in the table's order.
- **`title`** is written for the form, and the three differ. It names the subject and the finding, in at most 70 characters, never count-led, never a label about the post itself (`the short version`, `notes on`), never a teaser, never a thesis with a colon. The long form's title is what a search result shows, the regular's what a feed card shows, the short's what an image pin or a caption field shows. The long form's title is a sentence about the subject, whatever the voice: no first person, no opening article, no apposition joined by a comma or a dash (`<Name>, <description>`), with a verb carrying the claim instead (`<Subject> <verb> <reader or user> <outcome>`). It says what sets the subject apart and what it gives the reader, since coverage alone (the platforms or tools it works with) reads as a catalogue entry.
- **`model`** is copied exactly as the runtime reports it, quoted, and reads `unknown` where the runtime exposes none.
- **`creativity`** is the number the interview recorded, identical on all three files.
- **`links`** is the brief's set on the long and regular files. On the short file it is the one link that is the post's own material, or `[]` (Phase 7).
- **`hashtags`** is the brief's pool, in priority order, identical on all three files, with no `#` and CamelCase for multi-word tags.
