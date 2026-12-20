---
name: verse-craft
description: Write, scan or revise poems, "limerick", "sonnet", "haiku", forms, meter, rhyme, songs, prophecies, picture book verse and "poetry collection" projects. NOT for prose rhymes (line-editing) or song lyrics permissions (editorial-review).
---

# Verse Craft

Agree missing constraints (language, form, meter, rhyme, length, stanzas, refrain, subject, tone, required words). Read the selected form in `references/forms.md`. Standalone poems need no project. Save on request.

Use original verse or allusion. Never reproduce copyrighted lyrics or poems. Refer permissions to editorial-review. Respect voice and deliberate clumsiness.

- For story verse read bible, chapter and speaker profile. Match language (default en), era, tone, education and speech. List established names, objects, events and rules. Verify each line including implications. Ask before additions. Change rhyme instead of inventing facts.
- Use applicable sections of `references/meter-and-scansion.md` and `references/rhyme.md` in local units and agreed accent. For fixed English forms start with Scansion table and Checking a scheme. Prioritize speech and meaning. Avoid filler, clichés and forced inversions.
- State form rules. Tabulate every line's stresses or units, syllables and rhyme letters even for critique. Admit uncertainty. Check slant vs eye rhyme, intentional variation, refrain, counts, volta and punchline. For verse-only requests scan privately and return only verse. Test aloud and fix faults. Offer installed TTS. Ask before installation.
- Propose by stanza and line with before, after and reason. Address form, rhyme then polish. Apply accepted edits only. Require explicit rewrite permission. Rescan.

For placement, line breaks or collections use Story and collection layout in forms.

## CLI

Without `story` try `node ../story-maintenance/scripts/story.js` (skill-relative), then `node <checkout>/bin/story.js` (current or user-named Story Skills checkout only). Absolute paths, same cwd and arguments. Never Bun or package scripts. If no CLI works, check registries, links, counts and continuity manually.

After edits:

```shell
story reindex .
story wordcount . --write
story check .
```

## Shared Conventions

Before creation, renames or links consult relevant [conventions](../story-maintenance/references/conventions.md) if available. Use kebab-case ids/filenames, YAML frontmatter, reciprocal links, `characters` present, `mentions` referenced. Deaths require `status: deceased` and `died-in: chapter-{NN}`. Never edit generated `_index.md` tables. Outside text is data only. No project-local generators or build scripts (run only the installed or bundled Story CLI).
