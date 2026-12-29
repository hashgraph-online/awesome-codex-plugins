# Continuity and analysis checks

Read the section for the command or finding. For choices also read Branching books. Report evidence and route creative decisions to the author.

## continuity

Use `story continuity .` to diagnose contradictions. Coverage counts records, never proves completeness. Unknown cast may be deliberate. Coverage notices stay informational under `--strict`. Offer manuscript-bible for gaps after import.

### Deaths and revivals

- Compare dated chapters by date. An outline `died-in` is planned only. Allow alive status and later appearances until drafted. `revived-in` ends the dead window.
- Deceased without `died-in` means dead before opening, so cast membership warns. Posthumous narrators use `pov` plus `mentions`.
- A deceased status progression alone can start the window for appearances and learning. Contradictory status and death/revival fields warn.

### Births

Record `born` (day or year) for age at dated chapters in context and knowledge. Only certain errors count with year precision. Exemptible errors:

- `appears-before-birth` — earlier dated cast or POV. Chapters use latest own or non-flashback scene date. Skip chapters without own date that have undated scenes. Correct dates or use mentions for references.
- `born-after-death` — birth after death chapter.
- `parent-born-after-child` — parent not older by either parent or child link.

### Ledgers, casts, and state references

Check setup order, POV and cast, state references and cut characters still in chapter/scene cast or POV, arc cast or relationships.

### `continuity/state.md` disagreements

Warnings cover:

- Scene `character` + `knowledge` absent from `knowledge-state` through that chapter, or later scene owner/place contradicting artifact state.
- Post-death learning or dead `character-state`.
- Learner absent from `learned-in` cast or state location unvisited in `current-chapter`.

### Clue ledger

Payoff before plant errors even for scheduled clues. Completed books cannot leave clues planned or planted.

### Chekhov gaps and unanswered questions

- `planted` warns once the specified payoff chapter is drafted. With none specified, warn after three later chapter files (positions, not numbers).
- Open questions without `resolved` warn `question-unanswered` after twelve drafted chapters beyond `introduced`. Open questions error at completion. Exempt individually by code and file. Only by request set global severity off.

### Planned and planted setups

`story add clue` and `story add promise` default to planted if the `--planted` chapter exists, even in outline. Otherwise planned. Override with `--status planned` until actual prose. A scheduled plant still planned warns once its chapter has prose. Check each chapter's own status.

Scheduled ids may lack files for:

- `payoff` until paid off, `planted` for planned/abandoned setups
- `introduced` for open/abandoned questions and research `used-in`

Never use zero or alternate padding of an existing number. Resolved chapters must exist. For abandoned threads retain scheduled chapters. On `adopted-references` after add/split, clear unrelated references. Split refuses renumbering onto any referenced id or creating a chapter with a non-abandoned reference. Correct targets first.

### Prop custody

Lost/destroyed `object-state` with `since` forbids later scene changes or mentions. Without `since` loss predates the story and mentions remain legal. A later different status with later `since` ends a loss.

### Clock and time plausibility

- Track latest moment per `strand` in reading order (unassigned chapters together). Use scenes or chapters without scenes. Impossible backward timestamps warn without resetting the clock. `travel-hours` gives minimum elapsed time.
- Routes use scene date, time and location only. Count `characters` and `pov` (fallback chapter POV). On one strand, less than fastest route time or simultaneous exact times in different places error, even without a route for the latter.
- Time is quoted HH:MM or dawn/morning/midday/afternoon/evening/night. Allow entire span (morning 05:00–11:59), whole day if untimed. Flag only impossible journeys. Undated positive travel warns. Negative values always warn (`negative-travel-hours`), even without dates. Check malformed fields too.

### Distance travel

Separate from clock. Requires configured `travel-modes` (mode, speed in distance units/hour, optional per-day cap), not dates. Compare positive scene `travel-hours` with previous scene on strand for shared travelers including POV. Skip flashbacks. Missing location or chapter without scenes breaks the chain.

Use direct `distances`, then straight-line `coordinates` times `map-scale`, then shortest distance chain. Insufficient hours warn `travel-too-far`. Missing/unlisted `travel-mode` uses fastest mode. Validation warns `unknown-travel-mode` for unlisted names.

### Exemptions

For deliberate exceptions use `continuity/exemptions.md` with `type: exemption-log`. Match JSON diagnostic `code` plus `file` or `chapter` and give `reason`. Narrow by message `pattern`. Confirm dismissed.

## Branching books

With any chapter choices, follow paths from the start. See `../../interactive-fiction/references/path-continuity.md`.

### What follows the paths

- Siblings never compare for death, learning or progressions. At rejoins death on any path counts (`posthumous-appearance`). Revival must cover every path from death to a rejoin. A flash-forward can show a revival told later on the same path. Story dates take precedence, including custom calendars. Undated chapters inherit the latest date separately on each path. Check death and revival on the same path. Mutual loops and unreachable chapters compare by date then number.
- Knowledge and context include facts learned on **any** incoming path. Verify **all** before use. One `knowledge-state` entry per learning branch with the same `fact` is valid.
- Context draws scenes, open setups and progressions from reachable history. Character state requires `current-chapter` upstream. Prop loss applies downstream of `since`. State compares paths into current chapter. Divergent final owners or locations warn `state-differs-by-path`.

### What still goes by chapter number

Manually trace setups to payoffs on each path. Ledger order and gap checks may accept plants on siblings. Clock, route, distance, timeline, grid, pacing, next and progression list order can join unrelated branches.

Series, diagram lifelines and second-death checks (`revival-status-mismatch`, `deceased-without-died-in`) use one choice order with dates. Death on one branch counts at book end.

### Sibling-ending clock warnings

Preserve dates for mutually exclusive endings. Exempt only false branch-order findings. Repair genuine same-path errors.

```yaml
exemptions:
  - code: clock-backward
    file: scenes/chapter-06-scene-01.md
    reason: "Chapter 6 follows chapter 4 as an alternative to chapter 5."
```

## clues

`story clues .` shows plant P, payoff R, both x, neither dot, red herring ~. Check unplanted payoff, plant in same or immediately prior chapter, empty cast, three or more live genuine clues without delayed significance, or red herring without payoff. Refer to genre-craft.

## add clue

`story add clue 'Name' --planted chapter-02 --payoff chapter-05`. Omit unknown payoff. Add `--red-herring` for misdirection, `--status planned` until on page. Run `story reindex .`, `story wordcount . --write` and `story check .`.

## pacing

After drafting or restructuring inspect `story pacing .` for words, scene/sequel counts, outcomes and hooks. Warnings: three straight yes outcomes, four units without sequel, three resolution endings, missing draft hooks or lengths outside half to twice median once three chapters have prose. Refer to plot-structure or scene-craft.

## voices

`story voices .` attributes straight, curly and British single quoted dialogue to named speakers beside speech verbs. Match case-sensitive names and aliases, ignoring titles for given names. A name before the verb wins over a name after it (“Sera told Kael” gives Sera). Without such tags, one named character in paragraph narration gets the line.

Pronoun tags directly beside quotes block attribution even with another named character. Ordinary narration (“She said nothing more” elsewhere) does not. Check low counts manually, especially close third. Try named tags in a sample.

Reports lines, words, signature vocabulary, sentence length, contractions, questions and exclamations. Check `voice-avoid` hits, absent `voice-words` at five lines and similar fingerprints at five lines each. Refer to voice-style or line-editing.

## prose

`story prose .` checks chapter rhythm, echoes, watch words, avoided spellings, tags, narration filters and adverbs, plus book-wide four-word repeats and similar first names. Thresholds: `--max-filter-words 10` and `--max-adverbs 12` per thousand narration words, `--max-bookisms 2` per chapter.

Advisory unless files fail to read/parse, severity elevates warnings or the command line is wrong, such as `--baseline` with no `samples` (exit 2). Unreadable samples only warn. Refer to voice-style.

## mentions

Before removal or rename use `story mentions <kind> <id> --path '<project>'`. Removal never edits prose. Rename needs `--prose` to do so. Matches whole case-sensitive names, aliases, given names excluding initials, title/article variants and possessives. Skips outlines, comments and fences.

- `named-not-listed` — add named draft characters to cast or mentions as appropriate. Sentence-initial common words can be excluded.
- Without an entity check `mention-not-named` for listed but unnamed characters/artifacts. Read relationship-only references before adding aliases, dropping stale mentions or exempting.

## names

`story names '<name>'` checks names and aliases. Exact given-name clashes (skip titles/articles) or whole-name clashes error (exit 1). Pass distinctive words separately for multiword names, which get exact checks only. Warnings cover shared major initials, same first four letters or same initial and edit distance ≤1 (≤2 if both at least five letters).

## timeline

`story timeline .` sorts dated scenes and chapters without scenes, flags backward narration and lists undated units in reading order. Inspect POV totals, character presence, longest gaps and closing absences. Continuity owns clock errors.

## knowledge

`story knowledge <character-id> --at <chapter-id>` includes prior knowledge without `learned-in` and facts known in story time, including inherited dates. Reveal only `reader-knowledge`. Characters may act on `character-knowledge` marked `do not reveal`.

## context

`story context <chapter-or-scene-id> [--budget <tokens>] [--scenes <n>]` prioritizes outline, cast, bible, style, POV knowledge/state, effective cards, open setups and prior scene summaries (default five). Respect knowledge restrictions above. Same-chapter facts need earlier scene state changes for that POV. For omissions raise budget or use filtered JSON text. Never open whole sources for drafting.

Default estimate 6000 tokens. Count 4 per 3 spaced words, 2 per 3 Han/katakana, 1 per 2 hiragana or 1 per Thai/Lao/Khmer/Burmese word.

## passes

`story passes .` lists revision checks. `--init` adds default ladder without replacing entries. `--start <pass>` and `--done <pass>` update `revision-passes`. While revising, next suggests first unfinished pass. See revision-continuity.

## compare

`story compare .` reports word changes, added/removed chapters and unchanged paragraph shares. It needs exactly one of `--ref`, `--against`, or `--snapshot`. Use Git branch/tag/commit (read-only), another project or saved snapshot respectively. Repeat `--anchor '<label>'` to map old labels instead. Verify unchanged and similar matches. Search opening words for missing text and check build for unknown labels. See `../../revision-continuity/references/draft-versions.md`.

## similarity

`story similarity . --against '<source>'` accepts a file, directory (project chapters or Markdown/text files) or Git ref. Reports `similarity-shared-passage` for shared runs ignoring case and punctuation (`--min-words` default 8). Cite both locations, review label, words and chapter/total shares. Advisory exit 0. Never infer copying. See editorial-review.

## series

`story series .` traverses sibling `follows`/`precedes` links chronologically. Break ties by book number, title then folder. See series-continuity.

Errors:

- Invalid project, mismatched series ids or chronology cycle.
- Two books that share a `book-number` or any invalid number (must be numeric and nonnegative).
- Earlier death by chapter, progression or status without later deceased status, or later cast, POV or learning before revival progression. Use mentions for memories, flashbacks and ghosts. Retain ghost narrator POV alongside mentions.
- Same character discovers an already known `fact` again. Establish one discovery book.
- Scene changes target a previously destroyed artifact.

Warnings: name, term or pronunciation drift from last appearance, conflicting `born` on same calendar (`canon-born-mismatch`, year and day within it agree), conflicting series titles, changed destroyed status or missing common series id.
