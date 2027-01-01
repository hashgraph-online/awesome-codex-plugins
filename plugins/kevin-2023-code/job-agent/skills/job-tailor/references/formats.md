# Files, layout and formats

How the tailored résumé leaves: the PDF, a version to paste, a plain version for application forms, and the candidate's own design. LaTeX has its own file, `latex.md`.

## The PDF

- **Layout**: one column on white, a large name, one contact line, plain uppercase section headings, body text around 10 to 11 points with comfortable line spacing, margins around 0.6 inch. Color only as an accent on headings or employers. `tailor_resume` returns its file already laid out.
- **Order**: as in `tailoring.md`, unless their own résumé does it differently.
- **Paper**: US Letter for the US and Canada, A4 elsewhere.
- **Pages**: two at most, one when they want it (`fact-check.md`, "Length").
<!--local-->
- `job-agent pdf` fills the built-in template from Markdown: `# Name`, a contact line under it, `##` sections, `###` entries with a line under each, `-` bullets, `**bold**`, links. A headline goes at the start of the contact line. A language that reads right to left, or fonts for a script the computer lacks, need the candidate's own template or `latex.md`.
<!--/local-->

**The name of the file they upload** is `First_Last_Resume.pdf`, or `First_Last_<Role>_Resume.pdf` when they want the role in it; shorten the role at its first comma or bracket, leave it out when the name would pass 64 characters, and never put in a report number, a version or "final". The employer sees it.<!--local--> It is a copy: `cv.pdf` in the same folder stays the one you rebuild from, and the copy is made again after each rebuild.<!--/local--> For an application they attach by hand (an "easy apply", an email), tell them exactly which file to pick.

**A photo** goes on only where the market expects one (Germany, Austria, Switzerland and much of continental Europe) and only one they gave you. In the US, the UK, Canada, Australia and many markets where a parser reads first, it is a reason to set a résumé aside. Ask when unsure.<!--local--> The Job Agent template has no photo; a candidate who needs one adds it in their own template.<!--/local-->

**A consent line** for data processing, as some European employers ask for at the foot of a résumé, goes in only when the posting or the candidate asks, in the wording they give.

## Markdown to paste

For a candidate who already has a template or an editor they like, and wants only the tailoring. It needs no browser and works in every script, Chinese, Japanese and Korean included.

- The same steps as for the PDF; only the output differs.
- **Their headings, wording and order**, read from their résumé first. "Professional Experience" stays that. Don't invent or reorder sections.
- Skills in their categories, the relevant items first in each. Three or four projects. Education word for word, unless a certification this posting asks for should move up.
- Headings, prose and bullets only: no tables, images, HTML or code fences. Plain UTF-8, straight quotes, no long dashes from a word processor. Bullets with the mark their résumé uses.
- Check the facts before you hand it over (`fact-check.md`): nothing renders after this, so it is the last check it gets.
- Report the number of sections, the coverage, and the three missing terms that matter most.
- It is not an attachment. Never list it as the PDF.
<!--local-->
- It goes in `output/<company>-<role>/cv.md`, and `job-agent pdf` can still make the PDF from it later.
<!--/local-->

## A plain version for application forms

Only when they ask, or have a rule for it: a second version of the same tailored résumé, for forms that take pasted text or parse badly. The designed PDF stays the one they attach.

1. Finish the designed one first. A problem with this version never touches it.
2. Copy the content and fold the competencies into Skills on this copy only (`ats-check.md`, stage 1). Show the three findings there; don't act on them.
3. Check its facts again. The fold can't add a claim, but a late fix in the other version may not have reached this one. If something fails, fix the shared content and make both again; never patch only this one.
4. Hand it over as text to paste. Make a PDF of it only if they want one, with a name that can't be mistaken for the designed one.
<!--local-->

Keep it as `cv-ats.md` beside `cv.md`.
<!--/local-->

## Their own design in Canva

When their résumé is a Canva design, or they ask for one, and you have Canva tools: offer the choice between the plain PDF (fast, safest for parsing) and their own design (keeps the look). Without the tools or a design, use the PDF.

1. **Duplicate.** Never edit the original. Copy the design, or export it as a PDF and import that as a new one. Work on the copy and note its link.
2. **Read it.** List the text elements and match each to a section by its content: their name to the header, employers from the résumé to experience, schools to education, skill words to skills. If some can't be matched, show what you found and ask.
3. **Write the tailored text** as in `tailoring.md`, with one more rule: **each replacement stays within 15% of the length of the text it replaces**, counted in characters. The boxes have a fixed size, and longer text runs into its neighbour. Too long: condense it.
4. **Replace the text** in one editing session: summary, bullets, skills, projects. No match for a piece: try a shorter part of it.
5. **Close the gaps.** Boxes resize but their neighbours stay. From the top down: where the bullets of an entry end (top plus height), the next entry starts after the design's original gap (often about 30 px); move its date, employer, title and bullets together. Repeat for each entry.
6. **Look at a preview** of every page before saving: overlaps, uneven spacing, cut-off or tiny text. Adjust and look again until it is clean.
7. **Show them the preview and save only after they approve.**
8. **Export the PDF**, A4 or Letter as above, and check that the file really is a PDF: export links expire after a while, and an expired one returns an error page. Export again if it did.
9. Then the same fact, length and ATS checks as for any résumé. Give them the file and the design's link, so they can adjust it by hand.

If the import or the edit fails, say so, give the link to the copy, and make the plain PDF instead.
