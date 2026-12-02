# ATS notes

What the common applicant tracking systems usually ask, and where candidates get stuck, so you can warn them before they start. This is general, public knowledge. The systems change often and employers configure them differently, so go by `form.fields` and what the candidate tells you, not by this page. `prepare_application`'s `ats` names the system when the link says.

## Things that hold almost everywhere

- **Upload first, then check.** Most systems read the uploaded résumé and pre-fill fields. Parsers garble dates, split titles, merge employers and drop accents. Tell the candidate to upload first, then check every pre-filled field against the sheet.
- **Questions can appear late.** Choosing an answer can reveal a new required question. That is what "paste me anything that isn't on the sheet" is for.
- **Voluntary sections come last.** EEO and self-identification usually sit at the end. Those answers are theirs. See `references/answering-fields.md`.
- **The button text varies.** "Next" and "Continue" may lead to a review page, or may send. Tell them to treat any button that might send as the final one, and to read the page before pressing it.
- **LinkedIn or Indeed listing:** they press its Apply. An external Apply opens the employer's form: ask for its URL, and `prepare_application` reads its real questions. Easy Apply keeps them on the board, one step at a time, and some of these send in one click, so they check each step against the sheet before pressing Next. On an employer's form, an "Apply with LinkedIn" import button is optional: typing from the sheet means every field is one they checked.

## By system

**Greenhouse.** Usually one long page. Name, contact and résumé at the top, then the employer's own questions, then a voluntary EEO block. "Submit Application" is at the bottom. Some employers add an emailed security code before it goes in: the code is theirs to type.

**Lever.** Usually one page. The résumé upload pre-fills name and contact. Then links, an "additional information" box, the employer's questions, optional demographic questions. The button sends straight away, with no review page, so tell them to read the page through before pressing it.

**Ashby.** Usually one page, sometimes with an "autofill from résumé" step that can overwrite what was typed. If they use it, it goes first, then they check everything. Long free-text questions are common: have those drafts ready before they start.

**Workday.** Each employer has its own site and **its own account**, so expect a sign-in or create-account wall before the form. Warn them first. The account is theirs: they create it, and their browser or password manager keeps the password. Then several steps: personal information, experience (a résumé parse, so every entry needs checking), application questions, voluntary disclosures, self-identification, then a review page with Submit. Sessions time out, and many answers are picked from a list rather than typed. Expect it to be slow, and give them the sheet in the order of the steps.

**SmartRecruiters.** One or a few pages, with résumé parsing and a third-party profile import offered up front. The import is optional. The parsed experience needs checking either way.

**iCIMS.** Often starts with an email step, then an account or profile, then several pages, and it may repeat questions the résumé already answers. Frequently embedded inside the employer's own site. Any password step is theirs.

**Anything else.** The same approach: the sheet in the form's order, a warning about what usually trips people up, and they paste you what the sheet doesn't have.

## Where the form lives

- Greenhouse: `boards.greenhouse.io/<board>/jobs/<id>`, or the company's own careers page with `gh_jid=` in the address.
- Lever: `jobs.lever.co/<board>/<id>/apply`.
- Ashby: `jobs.ashbyhq.com/<board>/<id>/application`.
- SmartRecruiters: `jobs.smartrecruiters.com/<board>/<id>`.
- Workday: the employer's own `myworkdayjobs.com` site.

## Where candidates get stuck

- **Account walls.** They sign in or create the account themselves. Never ask for a password, and never suggest reusing one. If they are locked out, the site's own reset is the way.
- **A dropdown without their answer.** Help them pick the closest honest option. If none is honest, say so. Leaving it, or asking the employer, is their call.
- **A field that refuses a format.** Phone numbers with a country code, dates in the site's own order, URLs with `https://`. Give the answer again in the format it wants.
- **A length limit.** If a box cuts a draft off, shorten it with them rather than let the page cut it mid-sentence.
- **Multi-page flows.** Give the sheet in page order when you know it. When they come back with a question, ask which page they are on. "Save and continue" doesn't always keep everything, so tell them to check a page when they go back to it.
- **Timeouts.** A form left open too long can lose what was typed. The sheet has every answer, so starting a page again is quick.
