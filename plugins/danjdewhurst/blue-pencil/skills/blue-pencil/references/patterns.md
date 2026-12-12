# Pattern catalogue

Each entry has a stable ID. `scripts/bluepencil.py` reports hits with the same IDs, and review findings cite them.

## How to read this catalogue

Most of these patterns are a model's default choice: the phrase, rhythm, or structure that suits the widest range of readers. Any one of them is ordinary English. What gives a text away is several of them together, at one even tone, in a piece that never adapts to its reader. So:

- **Artefacts (A) stand alone.** One is enough evidence. Act on it in every mode except a proofread, where you name it and leave it, and a review, where you report it. Most artefacts are deleted, but each entry says what to do: A3 keeps the link, A5 and A10 are flagged for the writer, and A8 becomes plain text.
- **Everything else needs company.** A single hit is a place to look, not a reason to edit. Act on a cluster: three or more different patterns in a paragraph, or one pattern repeated as a habit across the piece. There are two exceptions. In a strict pass (humanise, de-AI), the user asked for the tells to go, so a single pattern the genre does not need goes too. A light edit may cut a single filler phrase (W6) you can name.
- **Genre comes first.** Passive voice in a methods section, a bulleted list in release notes, and a hedge in a clinical summary are correct. `genres.md` lists what each genre exempts.
- **Short texts get no rhythm notes, and a verdict only on request.** Below about 200 words, a text has too few sentences for the rhythm notes (R1 to R6) to mean anything, so give none. Phrase patterns, which means the A, P, E, W, S, and F families and R7, still work on short text: use them as the mode allows in a review, a light edit, a rewrite, or a strict pass. The V patterns need a longer text or `compare`. Give no reads-as-AI verdict unless the user asks for one, because a guess from a few sentences can mislabel a person's writing. If they ask, answer from the phrase patterns, artefacts first, and say that the short length limits your confidence.
- **Fix the thought, not the word.** A stock phrase marks the place where the writer stopped thinking. Swapping in a synonym keeps the shape that readers notice. Find what the sentence was meant to say, and say that.

Families: [A Artefacts](#a-artefacts) · [P Puffery](#p-puffery) · [E Evidence](#e-evidence) · [W Words](#w-words) · [S Staging](#s-staging) · [R Rhythm](#r-rhythm) · [F Formatting](#f-formatting) · [V Voice](#v-voice)

## A Artefacts

Material no person types on purpose. One instance is enough.

### A1 Leaked tool or citation markup

Citation and tool tokens from chat interfaces: `oaicite`, `contentReference`, `turn0search0`, `citeturn`, `grok_card`, `[cite: 1]`, `[web:1]`, `【4†source】`. Delete the token. If a citation was meant to be there, mark the gap: `[source needed]`.

### A2 Hidden characters

Zero-width spaces and joiners inside plain English words, soft hyphens, bidirectional controls, tag characters (U+E0000 to U+E007F, which can carry hidden text), and private-use characters such as U+E200 to U+E202, which ChatGPT leaves behind when visible citation markup is deleted. Some humanisers also insert them to confuse detectors. Delete them. Keep a joiner inside an emoji sequence or in a script that needs it (Persian, Devanagari), a byte-order mark at the start of a file, and the tag letters of a subdivision flag such as England's. The marks LRM, RLM and ALM count only on a line with no right-to-left letters.

### A3 Chat-tool tracking parameters

`?utm_source=chatgpt.com`, `utm_source=openai`, `referrer=grok.com` on pasted links. Remove the parameter and keep the link.

### A4 Chatbot scaffolding

The assistant talking to its user, pasted into a finished text: "Certainly! Here is the revised version", "I hope this helps", "Let me know if you'd like any changes", "Great question!", "Would you like me to expand on this?". Delete it. A real "Let me know if Thursday works" between two people in an email stays.

### A5 Unfilled placeholders

Template slots nobody filled: `[Your Name]`, `[Company]`, `[Insert link]`, `2025-xx-xx`. The scan also finds them in capitals (`[YOUR NAME]`) and in lower case when they start with "your" or "insert" (`[your name]`). Flag them for the writer. A deliberate gap marker such as `[churn figure needed]` is not an artefact, and neither is a mail-merge field the user means to fill later.

### A6 Model disclaimers

"As an AI language model", "As of my last knowledge update", "I don't have access to real-time information". Delete. A legal, medical, or financial disclaimer is not one of these.

### A7 Reasoning or tool syntax as text

Literal `<thinking>` tags, tool-call syntax, or a function call written out as prose. Delete.

### A8 Markdown in a plain-text destination

`**bold**`, `##` headings, or a pipe table in an email, SMS, form field, or CMS that will show the symbols. Convert to plain text. The scan checks this only with `--plain`, because it cannot know the destination.

### A9 Instructions to the prompter left in

Advice meant for the person who asked the chatbot: "Remember to verify these figures before publishing", "Replace this with a real customer example", "Adjust the tone to suit your audience". Delete it, or turn it into a gap marker if it points at a real gap.

### A10 Citations that do not resolve

A DOI, ISBN, URL, or case reference that does not exist, or that resolves to a source that does not say what the sentence claims. Editing is not fact-checking, so you do not have to verify every citation. When one looks wrong, flag it. Never repair it by inventing a better one.

### A11 Humaniser residue

Damage from tools that rewrite AI text to dodge detectors: a standard term replaced by a strange synonym ("counterfeit consciousness" for "artificial intelligence"), look-alike characters from other alphabets, inserted typos, or a sudden drop into simple, broken English. Restore the plain term and the correct spelling.

## P Puffery

The text makes things sound bigger than the evidence shows.

### P1 Significance inflation

An ordinary fact framed as a turning point, a legacy, or part of a broader trend: "plays a pivotal role", "marks a significant shift", "a testament to", "paving the way for", "in the ever-evolving landscape".

Fix: name the effect the source gives. If it gives none, cut the clause. If the brief says keep everything and the clause holds a real hope, keep the hope at its real size, in about as many words: "paving the way for a company-wide rollout" becomes "which should help the company-wide rollout". Never turn a hope into a fact ("the rollout is under way").

### P2 Participle tail

A clause tacked onto the end of a sentence with an -ing verb that pretends to analyse: "…, highlighting the team's commitment to quality", "…, reflecting broader industry trends", "…, ensuring a seamless experience". Corpus studies measure these at two to five times the human rate.

Fix: cut the tail, or, if the source states a real relationship, give it its own sentence with a subject. Do not turn a tail into a claim of cause the source never made.

### P3 Promotional tone

Brochure language where the genre wants plain description: "nestled in the heart of", "boasts", "groundbreaking", "game-changer", "unlock the power of", "supercharge", "elevate your", "transform your workflow", "seamless".

Fix: replace each adjective with the fact it stands for, if the source has one. In marketing copy, keep one clear promise and back it with a feature, number, or example from the source.

### P4 Notability padding

A list of media mentions, awards, follower counts, or titles instead of what the person or product did: "has been featured in Wired, TechCrunch, and Forbes". Keep the strongest one fact that matters to this reader, or cut.

### P5 Vague declarative

A sentence that claims weight and names nothing: "The implications are significant." "The stakes are high." "This is the deeper issue." Name the implication, stake, or issue from the source, or cut the sentence.

### P6 Comparison with no baseline

"significantly faster", "a healthy margin", "strong growth", "well within range". Each one claims a comparison the source never states. Keep the number and cut the adjective, name the baseline if the source has it, or mark the gap: `[faster than what?]`.

### P7 Aphorism formula

Fill-in-the-blanks wisdom: "Data is the new oil." "Trust is the currency of teams." "Clarity is a feature." Cut the slogan and state what is true.

### P8 Challenges and outlook formula

A stock closing section: "Despite these challenges, the project continues to thrive." "The future looks bright." "Only time will tell." Keep real constraints, dates, decisions, and next actions from the source. Cut the rest.

## E Evidence

The text hides who said, did, or knows what.

### E1 Vague attribution

Faceless authority: "experts agree", "studies show", "observers note", "it is widely believed". Name the source if the text gives one. Where the reader needs evidence, especially in a report, keep the attribution and put a gap marker next to it: "Analysts [source needed] suggest costs may fall." A passive "it has been suggested" still conceals the source. Keep both hedges. Never invent a source. Leave a named, traceable attribution alone. Where evidence is optional, flag the gap in the edit note and preserve the original attribution.

### E2 Speculation from absence

A gap in the record turned into a claim: "Little is known about his early years, suggesting he valued privacy." State what is documented and stop.

### E3 Vague connection

"associated with", "linked to", "in connection with", or a false range ("from medieval guilds to modern fintech") that names no real relationship. Name the relationship the source gives (built, funded, sued, tested), or cut.

### E4 Unexplained contrast

"Newer versions are unaffected." "Unlike other tools, it just works." The sentence says two things differ and never says how. Name the mechanism, part, or version from the source, or narrow the claim.

### E5 Process narration

The text describes how it was made instead of what it found: "After reviewing the available sources…", "A closer look reveals…", "This summary preserves the key points while ensuring neutrality." Give the finding. In a change note, say what changed, not what you kept.

### E6 False agency

An abstraction doing a person's job: "the data tells us", "the market rewards", "the decision emerged", "the culture shifted". Name who decided, measured, or changed what, if the source says. If it does not, a plain passive is more honest than a fake actor.

### E7 Hidden actor

Passive voice that hides a responsible party: "mistakes were made", "the decision was taken to". Name the actor when the source does and it matters. Keep the passive where the actor is unknown, irrelevant, or legally sensitive, and in genres that expect it, such as a methods section. This is weak alone: passive voice is ordinary English.

### E8 Narrator from a distance

A voice hovering above the scene: "People tend to…", "Nobody designed this.", "This is why…". Put the actual reader, actor, or situation in the sentence. Keep it in essays where the distance is the writer's chosen register.

### E9 Mood instead of mechanism

A feeling about the thing in place of what it does: "a workflow that gets out of your way", "SQL you can actually read", "keeps your data close at hand". Ask what the reader would see or do, and write that, from the source. Then try the swap test: if the sentence could sit unchanged in a competitor's copy, it says nothing about this product.

### E10 Fabricated specifics

Numbers, names, quotes, dates, anecdotes, or citations that no source supports. In a text you are editing, flag them. In your own output, never create them: concrete-sounding invention is worse than honest vagueness. `bluepencil.py compare` lists numbers, names, and quotes that appear in a rewrite but not in its source.

## W Words

Word choice that sounds produced rather than meant.

### W1 AI vocabulary

Words that models over-use, which drift with each model generation. The scan counts them; it never reports one on its own.

- **Tier 1, distinctive.** Look twice when two or more share a paragraph: delve, tapestry, testament, intricate, meticulous, pivotal, underscore, realm, showcase, multifaceted, myriad, plethora, commendable, paramount, burgeoning, cornerstone, beacon, embark, unwavering, indelible, bustling, vibrant, nestled, resonate.
- **Tier 2, common but over-used.** Act only at high density: enhance, foster, leverage, utilise, facilitate, streamline, bolster, cultivate, garner, encompass, robust, seamless, comprehensive, holistic, scalable, landscape, ecosystem, framework, navigate, elevate, empower, unlock, crucial, vital, transformative.
- **Not tells.** Ordinary words such as important, significant, key, and potential, and connectives such as however and therefore, show a skew only across millions of words.

Humans adopt these words too, and fluent non-native writers use many of them by habit. "Delve" in one sentence is a word choice. Keep "robust" and "scalable" where they carry their technical meaning.

### W2 Abstract metaphor nouns

Figurative nouns that sound precise: "the regulatory landscape", "a rich tapestry of", "the broader ecosystem", "our north star", "a load-bearing assumption", "the flywheel". Use the literal word: the rules, the market, the goal, the assumption the plan rests on. Keep the word when it is the literal domain term: a landscape architect, a biological ecosystem.

### W3 Business jargon

"circle back", "deep dive", "move the needle", "low-hanging fruit", "lean into", "actionable insights", "synergy", "paradigm shift". Use the plain verb or noun.

### W4 Copula avoidance

"serves as", "stands as", "functions as", "boasts", "represents" where "is" or "has" would do. Use the plain verb when it is accurate.

### W5 Nominalisation

An action buried in a noun: "the implementation of the migration", "provides an improvement in". Turn it back into a verb and give it a subject: "we migrated", "improves".

### W6 Filler phrase

Words that delay the point: "it is important to note that", "it's worth noting", "when it comes to", "at its core", "due to the fact that", "at this point in time", "one might argue". Cut the frame and keep the claim at its strength.

Wordy but human forms such as "in order to" and "the fact that" are not filler. Models and grammar tools remove them, so a writer's draft that has them is showing a human habit. Cut them only when the brief asks for tight prose.

### W7 Posture adverb

Adverbs that perform importance: "Interestingly,", "Importantly,", "Crucially,", "Notably,", "Fundamentally,". Cut the adverb, or name what is interesting.

Stance words are different: "really", "just", "actually", "probably", "I think". They mark how much a person means something, and models use fewer of them than people do. Keep them in personal and conversational writing.

### W8 Stacked hedge

"may potentially", "could possibly", "might perhaps": hedges that hedge nothing in particular. Keep one, at the strength the source gives. In academic, legal, and medical text, a hedge that limits a claim is correct; keep it.

### W9 Elevated synonym

"utilise" for use, "commence" for start, "endeavour" for try, "prior to" for before, "facilitate" for help. Use the plain word unless the genre or house style wants the formal one.

### W10 Invented concept label

A coined term that makes a passing observation sound like established theory: "the acceleration trap", "the supervision paradox", "what I call workload creep". Describe the thing in plain words. Keep a defined term that the piece uses consistently.

## S Staging

Sentence and paragraph moves that perform insight instead of delivering it.

### S1 Binary contrast

"It's not just a tool, it's a mindset." "This isn't about X. It's about Y." "Not because X. Because Y." "less a X and more a Y". The setup rebuts a claim nobody made.

Classify each one before you act:

- **Earned:** the source or brief names the misconception, and the contrast corrects it. Keep it.
- **Compressed:** a real distinction, said in the scaffold. Say the distinction plainly.
- **Decorative:** no one held the rejected view. State the positive claim and drop the contrast.

One per piece can stand. Two or more is a habit. The escalating version, which climbs from a plain claim to a lofty noun ("Support isn't a department, it's the heartbeat of the company"), is always decorative.

### S2 Negative listing

Suspense built by listing what something is not: "No setup. No friction. Just results." "Not a bug. Not a feature. A choice." Name what it is.

### S3 Dramatic fragmentation

Fragments for emphasis: "Every. Single. Day." "Read that again." "Let that sink in." "Full stop." One word in capitals for stress. Write the sentence. Keep fragments in fiction, speech, and a writer's established voice.

### S4 Throat-clearing and stock openers

An opening that announces the point: "Here's the thing:", "Let's dive in.", "The truth is", "In today's fast-paced world", "In an era where", "Have you ever wondered", "I hope this email finds you well", "I wanted to reach out". Delete it and start with the point.

### S5 Rhetorical self-answer

A question fragment answered at once, as a fake transition: "The result? Chaos." "The kicker? It was free." Write the statement. A real rhetorical question that the paragraph then explores is a human habit, so keep it. FAQ pages use question and answer by design.

### S6 Shadowboxing and phantom alternatives

Answering an objection nobody raised ("Don't get me wrong", "To be clear, I'm not saying"), or rejecting an option nobody proposed ("A tempting approach would be…"). Cut the defence, or state the objection if it is real.

### S7 Staged candour

A sincerity marker on its own: "Honestly?", "Real talk:", "I'll be honest with you". A writer who is honest by default does not need to say so. Cut it.

### S8 Summary closer and fractal recap

"In conclusion", "To sum up", "Overall,", "At the end of the day", or an intro that previews each section and sections that recap themselves. End on the last real point. Keep one summary in long documents that need it.

### S9 Stated moral and punchline endings

Each paragraph closes with its lesson or a quotable line: "And that's what matters." "This is what leadership looks like." Let the last fact or event end the paragraph. One pull-quote line in a piece can stand.

### S10 Engagement bait

"Agree?", "Thoughts?", "Here's what nobody tells you about", "Unpopular opinion:", "Whether you're a founder or a freelancer", "Not all X are created equal", "That's where X comes in". Make the claim and end on it.

### S11 Announced counts and framing clauses

"There are three reasons this matters." "Here are five key takeaways." "What changed is the retry logic." "The reality is that…". Name the items, and lead with the subject: "The retry logic changed." Weak alone: each form is normal English.

### S12 Signposting and stacked transitions

"Firstly… Secondly… Finally", or "Moreover… Furthermore… Additionally" across consecutive sentences, propping up an order the paragraphs already have. Delete most of them. Keep a connective that carries logic ("however", "so", "because") where the argument really turns, and keep numbered steps in procedures.

### S13 False balance

"On one hand… on the other hand… ultimately it's a complex issue." If the source leans one way, let the text lean too. If it holds no position, do not pick one for the writer; cut the scaffold and keep both points.

### S14 Re-explaining shared context

A reply that restates what the thread already knows and puts its answer last: "As you mentioned, the export fails when…". Lead with the verdict, decision, or action, then add only what the reader does not have.

### S15 List-itis

An argument chopped into bullets, each a full sentence, with the reasoning that connects them deleted. Write it as paragraphs. Lists are correct for steps, options, reference material, and release notes.

## R Rhythm

Patterns that live in the whole text, not in one sentence. The scan reports R1 to R6 as notes; R7 needs judgement.

### R1 Rule of three

Ideas packed into threes, again and again: three adjectives, three benefits, three short sentences. Use the number the content has. Where three items overlap, merge them. Where each carries a separate fact, keep all three and vary the sentence shape.

### R2 Uniform sentence length

Every sentence in the same band, often 12 to 20 words, with no short one and no long one. Let length follow the idea: a short sentence for the point, a longer one for the reasoning. Never add or invent content to vary the rhythm. The scan reports the coefficient of variation; human prose rarely falls below 0.3.

### R3 Uniform paragraphs

Every paragraph the same length and shape, often claim, support, summary. Let some paragraphs be one sentence and some be long.

### R4 Punctuation monotony

Only commas and full stops across a long text: no question, no colon, no semicolon, no bracket, no dash. Newer models write this way, often because someone told them to drop dashes. Do not add punctuation for its own sake; do keep the writer's semicolons, brackets, and questions.

### R5 Dash dependence

Em dashes used for every aside and hinge. The scan counts an em dash and a double hyphen used as one ("word--word"). The em dash is the best known and least reliable tell: many good writers use it heavily, and newer models avoid it. Compare with the writer's own rate before you change any. When dashes cluster with other patterns, or the user asked for a strict pass, thin the hinge dashes: change most of them to full stops, commas, or brackets as the sentence needs, and keep a dash where it reads best. Keep en dashes in ranges such as 2019–2024.

### R6 Repeated openers

Several sentences in a row that start with the same word, as a rhetorical device: "It's fast. It's simple. It's yours." Vary the openings, or merge the sentences.

### R7 Synonym cycling

One thing renamed for variety: "the parser", "the parsing engine", "the component". Pick the clearest name and repeat it. Readers take a new name for a new thing.

## F Formatting

Structure chosen by template, not by content.

### F1 Bold-label bullets

Every bullet starts with a bold label and the text only restates it: "**Speed:** Speed improves." Write plain sentences or plain bullets. A bold lead-in followed by new information is a normal documentation style; keep it.

### F2 Title-case headings

"## Strategic Global Partnerships" where the house style is sentence case. Use sentence case unless the publication says otherwise.

### F3 Teaser and stock headings

"The Hidden Cost of…", "Why X Matters", "Key Takeaways", "Challenges and Opportunities", "Awards and Recognition". Use a plain noun that says what the section covers.

### F4 Heading echo

A heading followed by a sentence that repeats it: "## Installation" then "This section explains how to install the tool." Delete the sentence and start with the first step.

### F5 Decorative emoji

Emoji as bullets or heading markers, 🚀 and ✅ in professional text, 🧵 and hashtag stacks on social posts. Remove them unless the medium and the writer use them.

### F6 Document skeleton

A horizontal rule between every section, a table for two facts, a heading over every paragraph, headings in a three-line reply. Give the content the structure it needs.

### F7 Over-compression

Arrows and dropped words in prose meant for someone else: "Config → validated → cached; retry on fail." Write the sentence. Keep compressed style in commit subjects, changelogs, and notes the writer keeps for themselves.

## V Voice

What is left when the tells are gone. These need judgement; the scan cannot see them, except through `compare`.

### V1 One altitude

Every paragraph at the same pleasant, confident level, with no doubt, no bluntness, no joke, and no irritation. Surface the tone the source already has. Do not invent one.

### V2 No position

Balanced points that never land, and conclusions that commit to nothing. If the source has a view, let the text hold it. If it has none, state what is true plainly instead of performing conviction.

### V3 Faked texture

Typos, slang, filler words, self-interruptions, or contractions added to make text sound human. This is what humanisers do, and it reads as damaged, not human. Never add texture the source lacks.

A register change the genre needs is different. Contractions in an email or "you" in instructions suit the medium, and a human editor would make the same change. Make it because the reader expects it, not to make the text seem less machine-made.

### V4 Voice drift

An edit that pulls the writer towards model house style: fewer contractions, less first person, fewer hedges and stance words, and longer words. It happens even when the brief says "keep my voice". `bluepencil.py compare` measures it and flags nine metrics:

- contractions, first person, hedges, and stance words per 100 words, when one drops by more than a third
- mean word length, when it rises by 0.25 characters or more
- mean sentence length, and questions, exclamation marks, and brackets per 100 sentences, when one moves by more than a third in either direction

"A third" is measured against the source's value, and a source rate below 0.5 per 100 is treated as 0.5. A metric that is zero in both texts is left out. Each flag needs a reason from the brief, or the original goes back.

## Keep these

Signals of a person at work. Do not edit them away. Three items have exceptions: a strict pass may cut a single pattern the genre does not need (the last item), because the user asked for that; you may thin the writer's dashes where they cluster with other patterns, or in a strict pass (R5); and "in order to" and "the fact that" may go when the brief asks for tight prose (W6).

- specific, odd, or dated details, and references only this writer would make
- mixed feelings, doubts, and points left open
- asides in brackets, self-corrections, and real rhetorical questions
- stance words and hedges: "I think", "probably", "very", "tends to"
- plain "is" and "has" sentences and plain verbs ("wrote", "fixed", "moved")
- a repeated term, used because it is the right name
- wordy human forms such as "in order to" and "the fact that"
- superlatives and definite claims the writer will stand behind
- the writer's own rate of contractions, dashes, exclamation marks, and semicolons
- a single "delve", a single dash, a single list of three
