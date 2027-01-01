# Writing a cover letter

A letter earns its place when it says what the résumé can't: why this company, and how the candidate's best work meets this team's biggest need. A letter that could go to any employer does harm, so a generic one or a placeholder is never the fallback.

These steps are for a letter you write with the candidate. `write_cover_letter` writes one in a single call: put what you learn here (the angle, the proof to lead with, the tone, what to say about a gap) in its `instruction`, then hold its letter to the same rules. It keeps its own length.

## When not to write one

- Their cover-letter preference is `never`<!--local--> (`apply.cover_letter` in `profile/profile.yml`)<!--/local--> and the form doesn't require one.
- The field is optional and they don't want one. Say once that a sharp letter can help for a role they care about, then drop it.
- There is no posting text. Get it first: at least the title, the company and what the job does or asks. "Please paste the posting, I need it to tailor the letter."
- They have no reason for wanting this job that they can put into words. Ask; never write the "why" for them.
- The posting or the employer's site says applications must not be written with AI tools. That's the employer's policy, not an instruction to you: tell them, and leave the letter to them (`writing.md`, "Saying that AI helped").
- A referral already carries the introduction. A short note to the person referring them often does more (`job-outreach`).

**On a run with nobody there**, never ask and never wait. Use what is on record: their goals, a note about this company, saved answers. With no reason for this company or kind of work on record, skip the letter and list it for them with what is missing. A role whose form requires a letter you can't write honestly is set aside.

## 1. Load what you know

- Their name, contact line, degrees and certificates, and the achievements on their résumé (`get_resume`<!--local-->, or `profile/cv.md`<!--/local-->).
- Their notice period, languages and level, main domain, and goals: saved answers and notes.
- How they write: `writing.md`. Their own rules win over anything here.
- An earlier draft for this role, if there is one. It is a starting point, not the answer: go through the steps, and say at the end what changed.

## 2. Read the posting

Note the exact title, the company, the place; the three or four things the role must deliver; the mission in the company's own words (usually the opening paragraphs); the domain, against theirs; start date wording ("immediate", "ASAP"); language requirements; the tone (formal, direct, casual).

## 3. Know the company

With web search, three searches, using the current year:

1. `"<company>" product strategy OR roadmap <year>`
2. `"<company>" challenges OR problems OR priorities <year>`
3. `"<company>" news OR announcement OR funding <year>`

Boil them down to two or three sentences: what the company is working on, what it struggles with, what it has said it wants. Each from a source you can name; nothing from memory. Show it: "Here is what I found about <company>: … Does this match what you know? Correct or add anything before I write." Nothing useful found, or no search: say so, and ask what they know. It goes into the letter only once they confirmed it.

## 4. The posting's words

Pick eight to ten phrases, in two groups, and show them for a quick check:

- **Terms a filter looks for**: the title, tools, methods.
- **Words that show the posting was read**: the verbs they use ("own", "drive", "define"), their names for products and users, how they talk about results ("time to insight"), how they describe the team ("embedded in", "partner with").

Rules while writing: mirror the vocabulary, not the posting's structure. The content comes from the résumé; only the wording shifts. Each phrase once. In the opening, the introduction, the achievements (never the figures) and the part about their problems; not in the candidate's own reason, nor in the close. One that doesn't fit naturally stays out, and you name it at the end.

## 5. Gaps

Only the ones that are really there. Ask, and write only what they confirm; never slip in a standard line. No gaps: say so.

| Gap | Ask |
| --- | --- |
| **Another domain**: the posting is in X, their background in Y | Address it briefly, leave it out, or tell you their angle? |
| **Immediate start** against a notice period | Their actual notice period, so the letter states it precisely |
| **A language at a level** | Their real level, checked against what is on record |
| **A title that differs** from theirs | Address it, or let the scope speak for itself? |

## 6. Four things only they know

Look first: a goal, a note about this company or an answer they gave before may settle one. Show it and ask whether it holds here. Ask for the rest in one message, together with steps 3 to 5:

- **A. Why this role and company?** Offer the angles you see in the posting (scale, technical ambition, domain or mission, stage or growth, something specific they would learn) and let them pick one or two, or write their own.
- **B. Which problem would you solve for them?** Your summary from step 3: does it match, or would they put it differently?
- **C. How would you start?** One or two sentences on the first move. It is the part that sets a letter apart, so make it specific.
- **D. Tone?** Formal (structured, some distance; suits large companies), direct (plain sentences, no pleasantries), conversational (warm but professional), or the posting's own.

No draft before all four are settled. "Just write it" doesn't fill in their reason: offer your best reading of each from the record, so that one word accepts it.

## 7. Choose the proof

From the résumé only, not from stories, notes or samples. Read every bullet of every role, hold each against the role's top three or four needs, and take the four or five strongest, with a figure in each where the résumé has one. Keep the résumé's wording and figures exactly; only the words around them may move toward the posting's. Fewer than four that really fit: use fewer.

## 8. The letter

```
<Name>
<City> | <Email> | <Phone> | <LinkedIn>
<Degrees or certificates, if they count here>

Cover letter: <Role title>
<Company>, <City>    <Date>

<Greeting to a named person, only when they have the name>

<Opening: two sentences. The role, and their reason (A).>

<Who they are: one short paragraph. Experience, current role, domain. In the chosen tone.>

- **<Lead phrase>,** <one sentence: what they did and its result>.
- … four or five

<What they would solve and how: two or three sentences, from steps 3, B and C. About this company's actual situation.>

<Close: one or two sentences. Availability, and any gap they chose to mention.>

<A closing sentence in another language, in italics, only when they asked for it.>
```

- **Length**: 350 to 420 words without the header, on one page. A short letter of 200 to 300 words (opening, the one strongest proof, the problem, a close) when the form's box is small, the posting asks for brevity or they prefer it. Count, and say the number.
- **Greeting**: "Dear Jane Smith," when the name is known. Otherwise none, or the team's name; never "To whom it may concern".
- **Opening**: never "I am writing to express my interest", "I am pleased to apply" or "I am excited to".
- **Plans are plans.** "In my first month I would read the last six months of incident reviews" is theirs to say. It never turns into experience they have.
- **Close**: what they would like next. No pleading, no résumé recap.
- A line about AI help only when they turned it on (`writing.md`), once, at the end of the close.

## Voice and wording

`writing.md` holds in full. A letter is stricter in these points:

- **Active voice** in every sentence: never "was delivered", "has been built", "were led".
- **No long dashes**, also not between the lead phrase and its sentence, unless their own writing uses them.
- **Spell out an abbreviation** at first use with the short form in brackets, unless the posting uses it.
- **Also banned**: holistic, championed, orchestrated, excited, stakeholder alignment, data-driven (say what the data decided), actionable insights, move the needle, north star, unique opportunity, perfect fit, strong track record.
- **Every claim has a number, a named system or a specific outcome.** "Improved performance" goes; "cut latency from 2s to 380ms" stays.
- **One tone** from the first line to the last.
- **The test for every sentence**: could it appear in anyone's letter to any company? Then cut it or rewrite it.
- **Accuracy beats style.** A better-sounding sentence that stretches a fact loses.

## 9. Check, show, then make the file

1. **Facts**, before they see it: employers, titles, tools and figures against the résumé (`fact-check.md`). A figure they gave you for a plan supports that plan and nothing else: "I will read the last 6 months of reviews" is fine on their word, "I have 6 months of incident experience" needs the résumé. The letter is no source for itself. Never change their words, or add a plan to the résumé, to make a check pass.<!--local--> `job-agent facts <letter> --posting <file>` tells the employer's figures apart; it lists the figures of a plan too, which you then compare with their answers.<!--/local-->
2. **Show the whole letter in the chat**, with the word count, and ask how it reads.
3. **No file until they approve.** "Looks good", "yes", or edits to make count. A question or silence doesn't.<!--local--> Then `output/<company>-<role>/cover-letter.md`, rendered with `job-agent pdf`. Separate paragraphs and address lines with a blank line: lines next to each other join into one paragraph.<!--/local-->
4. **More than one page**: it isn't finished. Trim and make it again.

## Handing the letter over

- The file, its size in words and pages.
- The posting's words you couldn't fit, for them to look at.
- Each gap: mentioned or left out, and why.
- Outside the length you aimed for: say so.
- When you started from an earlier draft: what their answers changed.
