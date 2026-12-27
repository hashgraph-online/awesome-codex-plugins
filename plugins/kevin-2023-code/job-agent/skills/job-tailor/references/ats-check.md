# ATS checklist

Most applications pass through an applicant tracking system that turns the file into text before a person reads it. The check is whether that text comes out whole: every section found, every title and date beside the right employer. The answer is a pass or a list of issues, never a score.

## What to check

Run it on the file they will upload, not only on the draft.

- **Real text.** The text can be selected and copied, and there is plenty of it (a few hundred characters at least). A scan or a picture of a résumé reads as empty.
- **One column.** No sidebars, text boxes or tables used for layout: two columns come out interleaved, line by line.
- **Standard headings** in the résumé's language: Experience, Education and Skills at least; Summary, Projects and Certifications when they have them. In another language, that language's standard words (Berufserfahrung, Expérience professionnelle, 職務経歴, الخبرة المهنية): never anglicize a heading. Drop an empty section.
- **Contact details in the body**: name, email, phone, city and links at the top of the page, not in a header or footer, which many parsers skip. Written out, with no phone, envelope or pin icon before them: an icon comes out as a stray character.
- **No words as pictures.** No skill bars, logos or icons standing in for text; nothing that matters inside an image.
- **Dates** in one format throughout ("Mar 2022 – Present", or "03/2022 – present"): the same month style, dash and word for now in every entry, education too. One date range per entry.
- **Each part in its place**: the title on the title line, the employer on its own, one entry per role.
- **Fonts and characters**: standard fonts embedded in the file, UTF-8 text, no characters that turn into boxes.
- **File**: PDF unless the employer asks for Word, named `First_Last_Resume.pdf` and nothing more.
- **Keywords where they count**: the posting's main terms in the summary (the top five), in the first bullet of each relevant role, and in the skills section, each only where the work backs it.
- **No tricks**: no hidden or white text, no pasted keyword lists. Systems and recruiters catch them, and they read as dishonest.

## How to read the file

- Extract the text from the PDF when you have a tool for it (a PDF reader, `pdftotext`) and read it top to bottom as a parser would: the headings come out as words, the sections in order, each date next to its role. Letter-spaced or small-caps headings can come out as separate letters, and text drawn by styling (icons, generated labels) can vanish.
- No way to read the file: check the Markdown or document it was made from, and say the rendered file wasn't checked.
<!--local-->
- The Job Agent template is one column with standard headings and real text by design, and its spaced-out headings extract as words; still read the text once.
<!--/local-->

## The safe fix, and what you only report

- **One safe fix**: a separate block of skill words ("Core competencies", "Highlights") folded into the Skills section, comma-separated under a heading parsers recognize. Same facts, same words. Do it on the tailored copy and say you did. A clean extraction doesn't prove the fold unnecessary: a parser can still miss a block it doesn't recognize.
- **Report, never fix yourself**: a title line that also names the employer ("Engineer, Acme Corp" in the title), a company name with a parenthetical ("Acme (acquired by Globex)"), an entry with more than one date range. Rewriting a title or an employer is changing a fact. Name the issue and the standard shape, and change it only on their word, in the tailored copy. Their master résumé changes only when they ask.

## Invisible characters

Text copied from a posting, a web page or a chat can carry characters nobody sees: zero-width spaces and joiners, direction marks, tag characters, variation selectors, soft hyphens. Remove them from anything that goes out. For a plain-text form field, also turn curly quotes into straight ones and long dashes into hyphens. Keep the joiners a script or an emoji needs (Persian, the Indic scripts).

## Market conventions

- **Photo**: expected in some markets (Germany, Austria, Switzerland), a reason to set a résumé aside in others (the US, the UK, Canada, Australia). Follow the market, and ask when unsure.<!--local--> The Job Agent template has no photo; a candidate who needs one adds it in their own template.<!--/local-->
- **Paper**: US Letter for the US and Canada, A4 elsewhere.

## The ATS answer

`ATS check: pass`, with one line on what you read (the PDF's text, or only the draft), or `ATS check: N issues`, then one line each: what, where, the fix, and whether it is the safe fix or theirs to decide.
