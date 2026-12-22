# Form and language targets

Use first-person, third-person-limited or third-person-omniscient POV and past, present, future or mixed tense. Greek and Cyrillic transliterate. Otherwise a title without ASCII alphanumerics uses the folder id.

From parent run `story init '{Title}' --form '{form}' --genre '{genre}' --sub-genre '{sub-genre}' --setting-era '{era}' --pov '{pov-style}' --tense '{tense}' --synopsis '{synopsis}' --theme '{theme-1}' --theme '{theme-2}'`. Single-quote shell values. Escape apostrophes as `'\''` (POSIX) or `''` (PowerShell). Never cmd.exe. Use POSIX for curly quotes.

In `story.md` keep `schema-version: 2`, `status: planning` and the generated plain values for form, POV and tense. Set `language` to the agreed tag. Keep Synopsis in the body.

- An explicit form sets `target-words` defaults: novel 80000, novella 30000, novelette 12000, short-story 5000, flash 1000, chapter-book 10000, picture-book 500. Serial and poetry-collection have none. Use `../../plot-structure/references/short-story-form.md` for short forms and verse-craft for collections.
- For zh/ja replace word target with `target-characters` (user target or defaults respectively: novel 200000/150000, novella 60000/80000, short-story 10000/20000, flash 1500/4000). Ask for unsupported targets. Change `count-unit` only by request.
