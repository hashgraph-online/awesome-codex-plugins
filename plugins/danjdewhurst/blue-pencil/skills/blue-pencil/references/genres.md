# Genres

A pattern that is a tell in one genre is correct in another. Find the card for the text, read its register, and apply its exemptions before the general catalogue in `patterns.md`.

Contents: [Email](#email) · [Chat and thread replies](#chat-and-thread-replies) · [Commit messages](#commit-messages) · [Docs, READMEs and code comments](#docs-readmes-and-code-comments) · [Pull request descriptions](#pull-request-descriptions) · [Release notes and changelogs](#release-notes-and-changelogs) · [UI text](#ui-text) · [Marketing and product pages](#marketing-and-product-pages) · [Social posts](#social-posts) · [Essays, blogs and opinion](#essays-blogs-and-opinion) · [Reports and memos](#reports-and-memos) · [Academic and scientific](#academic-and-scientific) · [Legal, medical, financial and policy](#legal-medical-financial-and-policy) · [Fiction](#fiction)

## Email

**Register.** First person, contractions, short paragraphs, one clear ask. Lead with the reason for writing: the decision, the request, the date. Warmth stays; servility goes.

**Common here.** S4 openers ("I hope this email finds you well", "I wanted to reach out", "Just circling back"), "Please do not hesitate to contact me", "As per my last email", a closing line that thanks the reader for something they have not done yet, and A8 markdown that the mail client will show as symbols.

**Exempt.** A conventional greeting and sign-off. A real "Let me know if Thursday works". Formality the relationship needs.

**After the cuts.** An email that loses its stock opener and closer should start with its point and end on its ask or last fact. Do not write new ones in their place ("I wanted you to hear it first", "We'd love to hear what you think"): they are inventions, and the shorter email is better.

## Chat and thread replies

Includes PR and issue comments, review replies, Slack and Teams threads.

**Register.** One thing per message: an answer, a decision, a question, or a link. Contractions, second person, and fragments are normal. Headings and bold-label lists usually are not.

**Common here.** S14 re-explaining context the thread already has, the verdict buried after the diagnosis, a recap of what the thread just agreed, F6 headings and tables in a three-line reply, and A4 "Great question!".

**The test.** Every sentence adds something this reader, in this thread, does not have yet. Lead with the verdict or action, then what changes, who owns it, and when. Keep file names, versions, and identifiers exact.

## Commit messages

**Register.** An imperative subject of about 50 characters (72 at most) that says what changed. A body, if any, says why: what the diff cannot show.

**Common here.** Vague subjects ("fix bug", "update stuff", "address comments"), preambles ("Comprehensive update:"), bodies that narrate the diff line by line, emoji the project does not use, and E5 notes about what was left alone.

**Exempt.** Compressed style (F7) in the subject. The project's own conventions for prefixes, scopes, and trailers win.

## Docs, READMEs and code comments

**Register.** Present tense, describing how the system works now. Second person for instructions. Identifiers, flags, paths, and error messages exact.

**Common here.** Diff-anchored prose in docs ("we added", "now supports", "was changed to"), comments that restate the code ("// loop over the items"), F4 heading echoes, P3 adjectives in a README intro ("a powerful, flexible, blazing-fast"), and E9 mood claims ("gets out of your way").

**Exempt.** Lists, tables, headings, and code blocks: reference material needs them. "Robust", "scalable", and other W1 words with a precise technical meaning. The system as the subject of a sentence ("the parser rejects…") when the system is the real actor.

## Pull request descriptions

**Register.** What the change does and why, the risk, and how to verify it. Short sections are fine where the venue renders markdown.

**Common here.** A summary that narrates every file, "This PR introduces a comprehensive…", a "Benefits" list of P3 claims, a recap at the end, and test plans that say "tested thoroughly" without saying how.

**Exempt.** Headings such as Summary and Test plan when the repo's template asks for them.

## Release notes and changelogs

**Register.** One line per change, the user-visible effect first, the version and date exact.

**Common here.** P3 hype ("we're thrilled to introduce"), E9 mood ("a smoother experience"), and P6 comparisons with no baseline ("much faster").

**Exempt.** Lists, terse fragments, and repeated sentence shapes: the format is a list.

## UI text

Labels, buttons, tooltips, empty states, error messages, and notifications.

**Register.** As short as the meaning allows. Verbs on buttons. Errors say what happened and what to do next. Match the product's existing terms exactly.

**Common here.** S4 throat-clearing ("Oops! Looks like something went wrong"), P3 adjectives in empty states, and A4 chatbot politeness in a system message.

**Exempt.** The rhythm notes (R1 to R6), as for any text under about 200 words: UI strings are too short for them. Give a reads-as-AI verdict only if the user asks, based on phrase patterns and artefacts, and say that the length limits your confidence. Judge each string on clarity, and fix a pattern listed above only where it makes the string less clear. A spelling-only brief changes only the misspelt words.

## Marketing and product pages

**Register.** One clear promise, backed by a feature, number, customer, or example from the source. Concrete beats exciting.

**Common here.** P3 booster verbs (unlock, supercharge, elevate, revolutionise), P6 claims with no baseline, S2 countdowns ("No setup. No friction. Just results."), S10 "Whether you're a X or a Y", SEO scaffolding ("The Ultimate Guide to…", "Everything you need to know about…"), and padded FAQ sections.

**Never.** Invent social proof, customer names, metrics, awards, or quotes. Mark the gap instead: `[customer quote needed]`.

**Exempt.** Persuasion, second person, short punchy lines in moderation, and one strong claim the source supports.

## Social posts

LinkedIn, X, Bluesky, Threads, newsletters.

**Register.** One real claim or story, in the writer's voice, ending on the point.

**Common here.** One-line paragraphs stacked for drama, S10 engagement bait, S3 fragments ("Read that again."), "As a [job title], I…" openers, F5 emoji bullets, 🧵 and "1/" markers, hashtag stacks, an exclamation mark on every line, F7 arrow chains, and markdown headings that the platform shows as plain text.

**Exempt.** Short paragraphs, first person, one question to the reader, and the emoji and hashtags the writer really uses.

## Essays, blogs and opinion

**Register.** A person with a position. First person, hedges, asides, and uneven rhythm are voice, not noise.

**Common here.** V1 one altitude and V2 no position, S9 a moral at the end of every section, S1 decorative contrasts, R1 threes, and P7 aphorisms.

**Edit less here.** Imitation of a writer's voice fails most in informal genres, so subtract rather than rewrite. Keep odd details, digressions, and opinions. A distant narrator (E8) can be a deliberate register.

## Reports and memos

**Register.** The decision or finding first, then the reasons and evidence. More nouns and fewer contractions than email is normal.

**Common here.** P1 inflation, E1 vague attribution, P8 "challenges and outlook" sections, S11 "three key pillars", F3 "Key Takeaways", P6 "healthy" and "strong" with no baseline, and S8 a conclusion that repeats the executive summary.

**Exempt.** Headings, tables, and one summary section in a long document. Passive voice where the organisation, not a person, acted.

## Academic and scientific

**Register.** Claims sized to their evidence, each with its citation, figure, or dataset. Formal vocabulary is the norm.

**Common here.** W1 stacks ("meticulously delves into the intricate"), "has garnered significant attention", "a growing body of literature", "this study sheds light on", E1 "studies have shown" with no citation, and "future research should explore".

**Exempt, and protect.** Hedges that limit a claim ("these results suggest", "under these conditions"); keep both parts of a stacked hedge such as "suggest that X may", because the modal carries the claim's strength. Passive voice in methods. "We" for the authors. A citation for every claim. When a hedge seems to be missing, flag it; do not add one.

## Legal, medical, financial and policy

**Register.** Plain, neutral, exact. Defined terms stay defined and are used the same way every time.

**Rules.** Never change a defined term, a figure, a dosage, a date, a condition, or a quoted clause. Keep every caveat that protects accuracy. Do not add personality, opinion, or certainty. Flag anything that looks wrong; do not correct it silently.

**Exempt.** Repetition of defined terms (never R7 synonym cycling), long sentences where precision needs them, passive voice, and formal vocabulary.

## Fiction

**Register.** The writer's style, including an ornate or mannered one, belongs to the writer. Flag it; do not strip it.

**Common here.** Names models over-use (Elara, Kael, Lyra, Thorne), "a breath she didn't know she was holding", "the air was thick with", hearts hammering against ribs, emotion shown only through the body, a moral stated at the end, and tidy resolutions.

**Flag, do not change.** Over-used names and tidy resolutions. Names and plot are the writer's decisions, and a new name or ending is invented story.

**Fix.** Cut the over-used phrase for the plain one, and end on the last event instead of a stated moral. Where feeling shows only through the body, let it show through what a character does or loses, but only through actions and losses the source already has. Do not invent events, backstory, or interiority; where the scene needs one, mark the gap for the writer.

**Exempt.** Fragments, dashes, repetition, and rhythm used on purpose.
