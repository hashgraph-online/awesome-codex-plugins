# Sending it: the candidate's setting

Who sends an application is the candidate's choice on TrueInterview (`get_shortlist` → `settings.apply_by`). With `agent`, the default, you fill in the employer's form in their browser and submit it, required fields only, from their records, and never invent a fact. With `me`, you hand over the answer sheet below and they send it. TrueInterview itself never submits anything.

## Sending it yourself (`apply_by: agent`)

1. Open `apply_url` (on a LinkedIn or Indeed listing, its Apply leads to the form). When `go_no_go` names another page the posting says to apply on, find the role there first.
2. If the page or an email from the employer shows this role already went in, don't apply: record it with `update_shortlist` `could_not_apply` (kind `already_applied`; on a server without it, kind `other` and a note that opens "Already applied"). A sign-in, an account, a verification code, a CAPTCHA, or your own app asking for permission to go on is the candidate's: ask them to take over. If they don't answer, record the role with `update_shortlist` `could_not_apply` (kind `sign_in`) and go on to the next. Name each such site once in your summary; when they say they signed in, `update_shortlist` `put_back` with kind `sign_in` and work those roles again.
3. Download `resume_file.url` to a local file (the link lasts an hour; call `prepare_application` again for a fresh one)<!--local-->, with `job-agent download '<resume_file.url>'` when you have the command line: it saves the file in the workspace, where a browser tool can read it,<!--/local--> and upload that file. The employer sees the file's name: upload it under exactly `resume_file.filename` (`letter_file.filename` for a letter), with no company, role, version or tool name added. Then fill every required field from the answers `prepare_application` gave; an optional one only where an answer is on file. If your browser cannot upload a file, don't submit without it: record the role with kind `other` ("needs the résumé uploaded") and hand the candidate the sheet below.
4. A question no record answers: ask the candidate. If they don't answer, record it with kind `required_question`. Never guess a fact about them.
5. Read once more what you or a drafting tool wrote: every number, date, employer, title and tool has a source in the records, or it comes out (`references/answering-fields.md`).
6. Submit once. A confirmation (a thank-you page, an email, a reference number) means it went in: log it (`references/logging.md`). A validation error: fix the field and submit again. No clear answer: don't submit twice; tell the candidate and check their email or the portal. With nobody there, record the role with kind `other` ("submitted, no confirmation shown"), not as applied.

## The handover

One message, in this order:

1. **The role and the link:** company, role and `apply_url`. On a LinkedIn or Indeed listing, they press its Apply to reach the form.
2. **The résumé to upload:** its filename and link (`resume_file`, good for an hour), the tailored file if they chose `tailor_resume`, or the local file they named.
3. **The answer sheet,** in the form's order: each label as the form prints it, then the answer. A dropdown answer is the option text to pick. A draft they approved goes in whole.
4. **The list:** what is theirs to answer on the page, what you left blank and whether it is required, and what you are unsure of.
5. **What to watch for** on this system, in a line or two.
6. **What happens next:** they open the page, fill it in and press Submit. They paste you anything the sheet doesn't have. They tell you when it went in, and you log it. (If they'd rather you send them, it is "Who sends" on `/agent/start`.)

## The sheet

Plain text, one field per line, so it pastes cleanly:

```
Stripe, Senior ML Engineer (Greenhouse)
Form:   <apply_url>
Résumé: Ada_King_Resume.pdf, <resume_file.url> (the link works for an hour)

First name → <from your résumé>
Last name → <from your résumé>
Email → <from your résumé>
Phone → <from your résumé, with the country code>
LinkedIn profile → <from your résumé>
Are you legally authorized to work in the United States? → Yes
Will you now or in the future require sponsorship? → No
Desired salary → $240,000 (you told me)
Why do you want to work at Stripe? → <the draft you approved, in full>
How did you hear about this job? → Company website (you told me)

Theirs on the page: gender, race, veteran status, disability (all voluntary)
Left blank:         Pronouns (optional), Website (optional)
Unsure:             "Years of Python experience": picked 5-7 from your résumé dates

Upload the résumé first: Greenhouse fills the name and contact fields from it, so check those against this sheet. Paste me any question that isn't here. Press Submit yourself, then tell me it went in and I'll log it.
```

On a real sheet every answer is the real value. Keep a draft's full text on the sheet, not a summary, so they can paste it as it is.

## While they fill it in

- **Wait for them.** You don't open the page, follow along or check it for them.
- **A question the sheet doesn't have:** they paste it, and you answer it from the same records, in the order `references/answering-fields.md` gives. An open question gets a draft, shown first. What no record answers, ask. Never invent a fact. Keep each new question and its answer for the log.
- **A sign-in, an account, a verification code or a CAPTCHA:** theirs. When you know this system asks for one, say so in the handover, so it doesn't surprise them.
- **Something sensitive you didn't expect** (bank details, a national ID number, payment, a fee): warn them. A real application rarely asks for this up front.
- **They ask you to fill it in or press Submit for them:** their setting is `me`; tell them to switch "Who sends" to My agent on `/agent/start`, and offer to go through the sheet with them field by field meanwhile.

## After they press Submit

They press it once. What they tell you decides the next step:

- **It went in** (a thank-you page, a confirmation email, a reference number): go to `references/logging.md`. Ask for the reference number, for the note.
- **A validation error:** ask what it says, word for word, and help put it right. A changed answer goes back on the sheet.
- **Nothing clear happened, or the page errored:** tell them not to press it again until they know whether it went in. Their email or the employer's portal will say. A double submission looks bad.
- **Not now:** nothing went in. Offer `track_application` with `status: "saved"`, so the role isn't lost.

Log it as applied only after they tell you it went in. Never tell them it went through on your own guess: say what they told you.
