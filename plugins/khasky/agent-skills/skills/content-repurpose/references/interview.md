# Interview - the six questions and the run's settings file

Phase 1 detail. Read it before the first question is asked.

## 1. The questions

Six questions, on as few screens as the UI allows (four, then creativity and the footer), otherwise in this order. Nothing is drafted, not a title and not a hashtag, until all six are answered. Never recover an answer from an older run.

1. **Output language** - `English` (Recommended) · `<detected source language> - same as the source` · `Other, type it`. For an English source option 2 reads `English - source language`. The answer binds every body and title. Code, commands, identifiers, model names, URLs and paths stay exact. An English pack is written in one variant of it, American unless the user or the voice profile names another; `humanize-en/references/spelling-variants.md` carries the families where that skill is installed.
2. **Editorial idea** - the ideas from Phase 0, the first marked `Recommended`, plus `Other - describe it`. With one idea the question is not asked, because a question with one option holds no choice and the question tool rejects it: the thesis is stated in one line before the interview as the selected idea, and the user corrects it in their own words if it is wrong. Where the user already named the idea or asked to keep what they wrote, it is not asked: the thesis is the selected idea. A custom idea the source cannot support is said so before drafting, with a narrower supported reading offered.
3. **Voice** - `First person` (Recommended for a personal feed) · `First person plural` · `Neutral third person` · `Voice profile from content-voice-learn (path)` · `Style guide from style-mimic (path)`. A profile or guide is read before drafting. First person is editorial stance, never invented hands-on experience.
4. **Emoji** - `1-5` (Recommended) · `0` · `type a number`. Under `1-5` each form draws its own count: 2 to 5 on the long form, 1 to 3 on the regular, 0 or 1 on the short, all capped by the family's baseline in `references/registers.md`. A typed number is the count for the long and regular forms, and the short takes at most one. `0` turns them off everywhere.
5. **Creativity** - `1 - Normal` (Recommended) · `5 - Medium` · `8 - High` · `Type a number from 1 to 10`. One ten-step scale: Normal is 1, Medium is 5, High is 8, and a typed number is recorded as typed. The option labels carry the number and the name and nothing else. What each level permits is in `references/creativity.md`; the floor there holds at every level: no invented experience, no fabricated specifics, no softened caveat, no changed number, no re-voiced command.
6. **Footer** - `Yes, add a footer` · `No` (Recommended when the user has not asked for one). On `Yes` a follow-up collects the text verbatim, several lines allowed. It goes into the regular and long forms, never the short (Phase 5).

Record the answers as `Output language`, `Selected idea`, `Voice`, `Emoji`, `Creativity`, `Footer`.

## 2. `run-settings.md`

**Then write `run-settings.md` in the run folder, before anything is drafted.** It is the run's own record, so a pack can be reproduced or re-run with one setting changed. One file, these lines, in this order:

```text
Run folder      <absolute path>
Started         <YYYY-mm-dd HH:MM:SS>
Source          <the path, URL or "pasted text" as given> -> source/<saved filename>
Forms           <short, regular, long, with the platforms each one serves>
Output language <answer>
Thesis          <the author's central claim, as recorded in Phase 0>
Editorial idea  <the selected idea in full, plus any not chosen>
Voice           <answer, with the profile or style-guide path where one was given>
Emoji           <answer as given>
Creativity      <n of 10, its level, and picked or typed>
Model           <the identifier the runtime reports, or "unknown" and why>
Footer          <no, or the text verbatim, indented so its line breaks survive>
Supplied        <the answers that arrived with the invocation, as flags or in the user's words>
User instructions <every other instruction from the user's words, verbatim, or "none">
Source type     <type>   Source family <family>
Media           <written at Phase 10>
```

Nothing is invented to fill a line: an answer never given reads `not asked`.
