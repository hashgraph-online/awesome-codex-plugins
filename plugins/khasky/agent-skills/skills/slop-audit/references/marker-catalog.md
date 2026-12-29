# Marker catalog

The numbered categories the audit reports against. Every entry carries its own check; verify it against the code before flagging, and hold each hit against the look-alikes table in `SKILL.md`.

### Comments (1–8)

1. Narration/tutorial: "check if…", "loop through…", "this function…".
2. Echo-JSDoc: restates the signature, param lists that add nothing.
3. Banner rows and section rulers: `// ====`, `// ----`, `/* ---------- Name ---------- */`, and the short labelled form a model reaches for most, `// --- HTTP`, `// --- the issuer key`. Hand-written code separates one block from the next with a blank line; a file needing a table of contents needs splitting.
4. Typographic glyphs in comment text: `— – … → ⇒ ↔ ≤ ≥ ± ≈ × ≠`, superscript digits and fractions (`² ³ ½`), `°`, primes, curly quotes, decorative bullets, emoji, non-breaking spaces. The test is the keyboard, not the length of this list: a developer reaches only what types in one keystroke — ``!@#$%^&*()_+-=`~|}{[]\":;'>?/.,<``, the letters and the digits — so a hand-typed comment says `-`, `->`, `<=`, `~`, `x`, `^2`, `1/2`, `deg`. Anything needing an alt-code, a compose key or a paste arrived from a generator.
5. Stale or false claims: drifted counts, version-pinned numbers, removed mechanisms, misplaced doc blocks sitting above the wrong definition. A TODO or FIXME is a claim too: one pointing at a ticket that is closed, at a reference that resolves to nothing, or waiting on a condition the code no longer has ("remove once the old client is gone" with no old client left) is false. Check all three before flagging — the reference resolves, the ticket is still open where the tracker is reachable, the condition still holds in the code — and record which one failed.
6. Change-narration: "now uses", "updated to", "used to be", "extracted from X so that…" — history of the edit instead of purpose of the code. Distinguish from incident provenance ("a standing timer once made this NaN"), which is load-bearing regression context and stays. The same family: a comment addressed to the reviewer, the prompt or the PR ("as requested", "per review", "changed this as you asked"), which talks to a conversation the file does not hold.
7. Drift-bait precision: "9,315 bytes measured off x.js, 5.4%", "~517 root entries in v17", "~30 modules import this" — measured numbers that silently rot on the next build/bump/refactor. Point at the mechanism or gate that enforces the property instead of the number it produced today.
8. Template stamps: the same sentence stamped verbatim across N sibling files. Accurate one-line pointers may stay; flag the pattern so the owner knows.

### Code (9–15)

9. Vague names: `data`, `result`, `item`, `helper`, `processX`, `handleThing`.
10. Misleading affordances: a `DEFAULT_*` prefix with no override path, an options object nothing ever passes, a wrapper adapting nothing. Check the affordance is real before flagging — `opts.x ?? DEFAULT_X` earns the prefix.
11. Impossible defensiveness: try/catch around calls that cannot throw (`getComputedStyle` on attached elements, `querySelectorAll` with a literal selector), environment guards for environments the import graph proves unreachable (`typeof document` in a module only content scripts import). Trust-boundary validation is the opposite of this — leave it.
12. Copy-paste drift pairs: two near-identical helpers where one has since fixed a bug the other still carries (two CSS-alpha parsers, one reading `color(... / 0)` as unpainted and the other as painted). The drift, not the duplication, is the finding — unifying it is a behavior fix, not cleanup.
13. Magic numbers with an explaining comment instead of a name; bare `setTimeout(fn, 500)` where a test elsewhere already names the delay.
14. Redundant type annotations restating inference.
15. Intra-file inconsistency: `instanceof` checks beside bare casts for the same shape, `setTimeout` beside `self.setTimeout`, one `/** */` block among `//` siblings — multi-session generation without a unifying read.

### Tests (16–19)

16. Vague titles ("works correctly") and step-narration comments.
17. Fake precision: assertions pinning irrelevant detail — `toBe("solid 2px")` where the requirement is "a visible focus ring" (`!== "none"`, width > 0).
18. Twin blocks and repeated mock strophes: the same 15-line assertion block or 10 copies of an auth-mock setup, extractable into one local helper.
19. Bare sleeps: `waitForTimeout(1500)` with no rationale where the suite otherwise annotates or polls.

### Docs, configs, CI (20–25)

20. Em-dash saturation and 2+ dashes per sentence; middot-joined lists (`a · b · c`); `…`/`→`/`✅`/`❌` decoration in plain markdown. The em-dash rate is a release property, not a model-agnostic constant (measured per 1,000 words it runs from 0 to over 10 across 2025–26 releases, with a human mean near 3), so count it relative to the rest of the repo's prose and the house style, never as a blanket rule; a doc with no em-dashes proves nothing either way. The keyboard argument in category 4 is different and stands: a glyph nobody types is a glyph nobody typed.
21. Negative-parallelism epidemic: "X, not Y" as the default rhetorical shape across docs *and* config comments. One is style; dozens are a fingerprint. Code-comment text is stricter: there the frame and its `rather than` twin are a finding on the first occurrence under 26, because a comment arguing against an alternative rots the day that alternative stops being one.
22. LLM list shape: emoji + bold lead + em dash, ten bullets in identical rhythm; badge walls with "coming soon" placeholders; rule-of-three prose.
23. Redundant restatement: a diagram restating the bullet list above it, the same rationale in the file header and the section.
24. Copy-pasted CI blocks: the same setup steps in every job, drifting independently — composite-action / template material.
25. Narrated config keys: `# Browser locale.` above `BROWSER_LOCALE=`.

### Comment and message diction (26)

26. Borrowed diction: a ceremonial verb where the plain one exists, in comment text or in a commit message. The closed list, the plain replacement for each entry, the sweep and the look-alikes are in `humanize-en/references/lexicon.md`, under Borrowed diction — the collection's one vocabulary inventory. Read it when that skill is installed and report against its wording, so a fix pass and this audit name the same entries.

### Comment shape (27–28)

27. Label-colon openers: a short phrase, a colon, then the explanation of that phrase — `// Stable across retries either way: the stored key for rows written since enqueue started stamping one, the id+ts derivation for older rows.` The head announces the topic and the tail explains the head, so the fact lands only in the second half; a developer writes one sentence carrying it. Count the pattern across the file — a repo where every third comment opens this way is a stronger finding than any single line. A colon joining a name to its value (`// Firefox: no support before 121`), a list, a URL, a ratio or a clock time is ordinary punctuation and no finding. The locating variant counts under the same number: a comment whose first clause places itself — "Validated here rather than where it is consumed:", "Done at this level because", "Kept in this module so that" — spends it on what the reader can see, and where a `rather than` follows it argues against a placement nobody proposed (26 covers that half).
28. English inflection glued to a code identifier: `signInThroughAuthPage's loop`, `the useStates`, `two config.jsons`. The suffix breaks the grep the next reader runs on that name, and the possessive is the register of prose about people. A symbol whose own spelling ends in `s`, and a comment in a codebase whose house style genuinely writes identifiers as nouns, are no finding. A platform, service or product name standing in front of the thing it owns is the same finding: `X's data-testid`, `GitHub's star-form action`, where the pair the reader greps is `X data-testid` and `GitHub star-form action`. Only that position — the same name as an ordinary subject keeps its possessive (`that site's to define`).

### Spelling variant (29)

29. Mixed variants of English in one repository's prose: `colour` beside `color`, `behaviour` beside `behavior`, `centre` beside `center`. Sections generated at different moments drift apart with nothing holding them together, so the mix is a generation tell rather than a style preference. Report the variant the prose is mostly in, the count of departures and the words; where neither variant leads, American is the default. Never count a quotation, a proper noun, an identifier or a package name, and never decide the variant on `-ise`/`-ize` alone, which splits inside British house styles. `humanize-en/references/spelling-variants.md` carries the families and the exclusions; without that skill, the counting rule named here is the whole check.

#### Values copied out of the code (30)

30. A comment spelling a value the code declares: the four lengths of a border-radius shorthand written out to show which corners round, a width floor quoted as `max(18em, ...)`, a `max-height: 28em`, a colour, a timeout, a retry count, a bare number mirroring a constant — and equally a selector, a class name or a key the source holds, `.some-grid`, `data-testid="x"`, a storage key spelled in prose. Where 7 flags a measurement that rots on the next build, this flags a duplicate that rots on the next edit of the line beside it, and the rename sweep that catches every other copy does not read comments. The finding is the copy, not the explanation: what the value is for is exactly what the comment should keep. No finding where the repo declares the value nowhere (a protocol's fixed field width, a vendor limit, a spec's cap) and the comment names what fixes it, or where the value is the subject being documented (a migration note about the constant that changed, a comment on the declaration itself).

### Comment list layout (31)

31. Padded list indentation inside a comment block: bullets or numbered steps pushed right under an intro line, continuation lines aligned to the marker, runs of `//   ` holding a hanging indent. A developer typing `//` per line gets no free indentation and adds none; the layout is a rendered answer pasted into a comment, and it usually arrives with the list itself already being three sentences that wanted to be one. Report the block, not each line. Indentation that mirrors real nesting the comment is documenting — a tree, a directory listing, a protocol frame — is content and no finding.

### Leftovers (32–33)

32. Commented-out code: a block of statements disabled by comment markers instead of deleted. Version control already holds it, and nothing compiles, tests or renames it, so it rots faster than the code around it. Report the block with its line span. Where a line beside it gives a reason the alternative was kept (a disabled path for a platform that still ships, a fallback waiting on a named condition), say so on the finding: the reason is what survives, the code is not.
33. Leftover debug output: debug prints and dumps on a production path, breakpoint and `debugger`-style statements, a toggle hard-wired to true or false (`if (true)`, `DEBUG = 1` committed), a temporary flag nothing ever flips. Check the path is shipped and the output is not the feature — a CLI's own stdout, a logger call at debug level through the project's logger, and a flag a config or environment actually sets are no finding. Mark every hit a behavior change on the finding: removing it changes what runs.
