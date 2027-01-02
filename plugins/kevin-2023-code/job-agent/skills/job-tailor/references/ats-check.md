# ATS checklist

Most applications pass through an applicant tracking system that turns the file into text before a person reads it. The check is whether that text comes out whole: every section found, every title and date beside the right employer. It says nothing about fit or about facts (`fact-check.md`). It advises; it doesn't stop an application.

Two stages, because parsing is decided in two places. **The content** first: what the sections are called and what sits in a title or date line. Then **the file**. A file can be built perfectly and still parse wrong because of its content, so a clean file never proves the first stage unnecessary.

## Stage 1: the content

**One safe fix, which you make**: a separate block of skill words ("Core competencies", "Highlights", tags) folded into the Skills section as one comma-separated line under a heading parsers recognize. Tags that are only spaced apart run together into one long word, and a heading parsers don't know is often dropped with everything under it. Same facts, same words, no duplicates; when that line already exists, merge into it. Do it on the tailored copy and say you did. The designed version for a human reader may keep its block when there is a separate plain version (`formats.md`).

**Three findings you report and never fix yourself.** Each needs a decision only they can make: changing a title or an employer is changing a fact, and a silent rewrite is worse than the parsing problem.

| Finding | Example | What goes wrong | The question for them |
| --- | --- | --- | --- |
| **Employer in the title** | "Engineer, Acme Corp" as a title; common in consulting and agency work, where the client's name reads as part of it | The parsed record gets an employer that isn't one | Is that name an employer, a client, or part of the title? |
| **Parenthetical in the employer** | "Globex (Cloud Platform Division)", "Acme (acquired by Globex)" | The whole string becomes the employer's name, and a search for the employer misses it | Where should that detail go: the title, the location, a bullet, or nowhere? |
| **More than one date range in an entry** | "2017 – 2019, 2021 – 2023" | Two stints read as one | Which bullets belong to which stint? |

Make the change they choose in the tailored copy. Their master résumé changes only when they ask.

## Stage 2: the file

Run it on the file they will upload, not only on the draft and not on an earlier copy. Score it out of 100: take off a check's points in proportion to how badly it fails, and write one issue for every deduction.

| Points | Check | What to look for |
| --- | --- | --- |
| 20 | **Standard headings** | Experience, Education and Skills are there under recognizable names; Summary, Projects and Certifications help when they have them. An empty section is dropped, heading included |
| 20 | **One column** | No sidebars, text boxes, parallel columns or tables used for layout, and never a table in a table: they come out interleaved, line by line. A single flat list set as a table doesn't change the reading order and is fine |
| 15 | **Real text** | It can be selected and copied, at least 300 characters of it. A scan or a picture of a résumé reads as empty |
| 15 | **Contact details in the body** | The email most of all, then phone, city and links, at the top of the page and not in a page header or footer, which many parsers skip. A title block at the top of the body is body text |
| 10 | **No words in pictures** | No skill bars, logos or drawn text standing in for words. A photo, a logo or an icon with no text in it is fine |
| 10 | **Standard fonts** | Embedded in the file. Exotic ones can extract as wrong or missing characters |
| 5 | **UTF-8** | Accents and symbols survive |
| 5 | **Nothing hidden** | No white or hidden text, no pasted keyword lists. Systems and recruiters catch them, and they read as dishonest |

- **Critical** (the file can't be read properly: no text, no reachable email, no Experience heading, scrambled columns), **warning** (part of it may be lost) or **info**.
- **Pass** is 70 or more with no critical issue. A critical issue fails it whatever the total.
- The number is about the file's structure only. Say so, and never set it beside the match percentage or a grade.

**Advice, without points:**

- **Dates** in one format throughout ("Jan 2020 – Mar 2023", or "03/2022 – present"): the same month style, dash and word for now in every entry, education too. Years only is fine when every entry does it.
- **Contact details written out**, with no phone, envelope or pin icon before them: an icon comes out as a stray character.
- **Each part in its place**: the title on the title line, the employer on its own, one entry per role.
- **The file**: PDF unless the employer asks for Word, named as in `formats.md`.

**Headings follow the résumé's language.** Berufserfahrung, Expérience professionnelle, 職務経歴 and الخبرة المهنية count exactly like Work Experience. Never translate a heading into English to satisfy a checker: that makes a worse résumé for its market.

## Keyword coverage, apart from the score

When there is a posting or a target title: how many of its terms the text has, and which are missing. Match a job title as a whole phrase, and split one that joins two roles ("Data Engineer / Analyst", "Entwickler und Architekt"). Terms count most in the summary (the top five), the first bullet of each relevant role and the skills section, each only where the work backs it. Coverage never changes the score, and no term goes in just to raise it.

## How to read the file

- Extract the text from the PDF when you have a tool for it (a PDF reader, `pdftotext -layout`) and read it top to bottom as a parser would: headings as words, sections in order, each date next to its role.
- Two faults show only there, in a file that passes everything above: a **heading broken into letters** by letter spacing or small caps ("P R O F E S S I O N A L S U M M A RY"), and **text drawn by styling** (bullets, icons, generated labels) that vanishes. Different tools extract differently, so clean in yours doesn't promise clean in theirs.
- Without a tool: open the PDF, select a line and copy it; it should paste as the same words. The file should open without a password.
- No way to read the file: check the Markdown or document it was made from, and say the rendered file wasn't checked. Not checked is not passed.
<!--local-->
- The Job Agent template is one column with standard headings and real text by design, and its spaced-out headings extract as words; still read the text once.
<!--/local-->

## Invisible characters

Text copied from a posting, a web page or a chat can carry characters nobody sees: zero-width spaces and joiners, direction marks, tag characters, variation selectors, soft hyphens. Remove them from anything that goes out. For a plain-text form field, also turn curly quotes into straight ones and long dashes into hyphens. Keep the joiners a script or an emoji needs (Persian, the Indic scripts).

## The ATS answer

In the candidate's language:

1. `ATS check: pass, 95/100` or `ATS check: 2 issues, 78/100`, with what you read (the PDF's text, or only the draft).
2. The fold, if you made it.
3. One line per issue: what, where, why it matters, the fix, and whether it is done or theirs to decide.
4. The keyword line, if there was a posting.

Fix the critical ones and the warnings, usually in the layout, and check once more.
