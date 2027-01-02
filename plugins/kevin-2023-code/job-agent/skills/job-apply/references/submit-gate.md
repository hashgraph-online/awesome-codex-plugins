# Sending it: the candidate's setting

Who sends an application is the candidate's choice on TrueInterview (`get_shortlist` → `settings.apply_by`). With `agent`, the default, you fill in the employer's form in their browser and submit it, required fields only. With `me`, you hand over the answer sheet below and they send it. TrueInterview itself never submits anything.

## The last check

A quick look before Submit catches most of what goes wrong:

1. **The right job:** company and posting are the ones you prepared for.
2. **Every required field** holds an answer, read from the page (the sweep in `references/filling-the-form.md`).
3. **The page matches the sheet:** the right option picked, no text cut off, no value in the wrong block.
4. **The files:** the right résumé is attached under the right name, once; the letter where a letter belongs.
5. **The claims** you wrote have a source in the records.

## Sending it yourself (`apply_by: agent`)

1. Open `apply_url` (on a LinkedIn or Indeed listing, its Apply leads to the form). When `go_no_go` names another page the posting says to apply on, use that page.
2. The page or an email from the employer shows this role already went in: record it with `update_shortlist` `could_not_apply` and kind `already_applied`, and go on to the next. A sign-in, an account, a verification code or a QR scan is the candidate's part (already signed in: go ahead): record the role with kind `sign_in`, name each such site once in your summary, and when they say they signed in, `update_shortlist` `put_back` with kind `sign_in` and work those roles again.
3. Download `resume_file.url` to a local file (the link lasts an hour; call `prepare_application` again for a fresh one)<!--local-->, with `job-agent download '<resume_file.url>'` when you have the command line: it saves the file in the workspace, where a browser tool can read it,<!--/local--> and upload that file as you got it, under exactly `resume_file.filename` (`letter_file.filename` for a letter): the employer sees the name. Then fill the required fields from the answers `prepare_application` gave. If your browser can't upload a file, record the role with kind `other` ("needs the résumé uploaded") and hand the candidate the sheet below.
4. A question with no answer on file: the likeliest one, as `references/answering-fields.md` says, and named in your summary. A candidate who chose to be asked: ask them if they are there, else kind `required_question`, and go on.
5. Submit, then look at what the page says ("Did it go in?" below). It went in: log it right away (`references/logging.md`). A validation error: fix the field and submit again. No clear answer: see "Submitted, no confirmation" below.

## Did it go in?

| What you see | It means | Then |
| --- | --- | --- |
| A thank-you page, "application received", a reference number | It went in | Log it, with the number or the page's words in the note |
| An email from the employer or its system that confirms it | It went in | Log it, with the date of the email |
| The application listed as submitted in the employer's portal | It went in | Log it |
| The candidate says it went in | It went in, on their word | Log it |
| An error on a field; the form is still there | It did not go in | Fix that field and send again |
| The page says the submission was refused | It did not go in | Kind `other` with the page's words; the sheet is there for the candidate to send it |
| The form is empty again, a spinner that never ends, an error page, the careers page with no message | Unknown | Their email or the employer's portal shows it |

### Submitted, no confirmation

It may have gone in, so it counts as sent until the candidate says it did not. It is not logged as applied, and it is recorded where the next run looks before it prepares anything:

- **A role with a `job_id`:** `update_shortlist` with `could_not_apply`, kind `other`, note "submitted, no confirmation shown". It stays out of every search until it is put back.
- **A role without one** (a pasted link, a role from the employer's own board): `track_application` with `company`, `role`, `job_url`, `status: "prepared"` and the same words as `note`. The tracker's list shows the status and not the note, so a `prepared` row for a role with no `job_id` means "ask whether it went in".
<!--local-->
- **With the command line, in both modes:** `job-agent list skip --company '…' --role '…' --url '…' --kind other --note 'submitted, no confirmation shown'`.
<!--/local-->

Name it in the summary: "Acme, Data Engineer: sent, but the page showed no confirmation. Did you get an email?" It went in: log it as applied. It did not: put it back (a `prepared` row goes to `saved`, by its `application_id`).

## The handover

One message, in this order:

1. **The role and the link:** company, role and `apply_url`. On a LinkedIn or Indeed listing, they press its Apply to reach the form.
2. **The résumé to upload:** its filename and link (`resume_file`, good for an hour), the tailored file if they chose `tailor_resume`, or the local file they named.
3. **The answer sheet,** in the form's order: each label as the form prints it, then the answer. A dropdown answer is the option text to pick.
4. **The list:** what you worked out, and any required question that is still open.
5. **What to watch for** on this system, in a line or two, a sign-in included.
6. **What happens next:** they open the page, fill it in and press Submit. They paste you anything the sheet doesn't have. They tell you when it went in, and you log it. (If they'd rather you send them, it is "Who sends" on `/agent/start`.)

## The sheet

Plain text, one field per line, so it pastes cleanly:

```
Stripe, Senior ML Engineer (Greenhouse, one page)
State:  ready to send, not sent
Based on: your résumé for ML roles; match 84%
Form:   <apply_url>
Résumé: Ada_King_Resume.pdf, <resume_file.url> (the link works for an hour)

First name → <from your résumé>
Last name → <from your résumé>
Email → <from your résumé>
Phone → <from your résumé, with the country code>
Are you legally authorized to work in the United States? → Yes
Will you now or in the future require sponsorship? → No
Desired salary → Open to discussion
Why do you want to work at Stripe? → <the answer, in full>   [612/1000 characters]
Tell us about a project you led → <the answer, in full>   [limit unknown]
How did you hear about this job? → Company website
Gender, race, veteran status, disability → Decline to self-identify

Worked out:    "Years of Python experience": 5-7, from your résumé dates
Worth knowing: the role is an 18-month contract; ask about renewal

Upload the résumé first: Greenhouse fills the name and contact fields from it, so check those against this sheet. Paste me any question that isn't here. Press Submit, then tell me it went in and I'll log it.
```

On a real sheet every answer is the real value, in full, so they can paste it as it is. Number the lines when they will paste many of them. A required question that is still open reads "Ask you: <the question>".

## While they fill it in

- **A question the sheet doesn't have:** they paste it, and you answer it the same way. Keep each new question and its answer for the log.
- **More of the form than you have seen:** ask for the next part (another screenshot, or the questions pasted) until the whole form is covered.
- **They ask you to fill it in or press Submit for them:** "Who sends" on `/agent/start`, switched to My agent, makes it yours.

## After they press Submit

- **It went in:** go to `references/logging.md`. The reference number is useful for the note.
- **A validation error:** help put it right. A changed answer goes back on the sheet.
- **The site shows a stored profile or a preview:** worth comparing with the résumé (`references/ats-notes.md`, SuccessFactors).
- **Nothing clear happened:** their email or the employer's portal will say. Until then it isn't logged as applied.
- **Not now:** `track_application` with `status: "saved"` keeps the role.
