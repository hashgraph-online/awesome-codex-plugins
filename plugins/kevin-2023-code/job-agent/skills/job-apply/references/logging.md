# Logging the outcome

Once the application went in, record it, so the candidate's TrueInterview tracker stays true and the prep plan knows about the role: right after you submitted it and saw the confirmation, or when the candidate says they sent it.

## The call

Call `report_application` with `submitted: true`, `fields` as they were filled in, and:

- **The job:** `job_id` (from `search_jobs` or `get_job`); without one, `company` and `role`, with `job_url` (the employer's posting) beside them. A link alone names no role and is refused.
- `applied_at`: today's date as `YYYY-MM-DD`, unless it went in on another day.
- `note` (optional, up to 1000 characters): the proof that it went in (the reference number, or the page's words), which résumé and letter went with it, by filename and version, and the agency when it went through one.

Check first that the row or the job is the one whose form was sent: the same employer and the same posting (`references/preflight.md`, 3). Another opening at the company is its own application and gets its own row.

For `fields`, start from the sheet: each `label` as the form prints it, its `type` (`text`, `textarea`, `select`, `multiselect`, `checkbox`, `file`, `date` or `number`) and `options` when you have them, and the `value`. Take no `max_length` along: this tool refuses it. Add the questions the sheet didn't have, with the answers that went in. When the candidate sent it, use what they tell you they changed; without that, the sheet. Send what the form held: free text exactly as it went in, the options that were chosen, the short answers (pay, start date, availability, authorization).

An answer you worked out is not the candidate's word. The server knows the ones it worked out or left to you, from the `prepare_application` call that had the field, and doesn't keep those as theirs. One it never saw (a question that turned up later): call `prepare_application` with it as `form_fields` first, or leave it out of `fields` and put it in the `note`.

It logs the role as applied (`tracked`), keeps the answers no record held for the next form (`answers_saved`), and keeps the form's questions, never the answers, so the next candidate gets the full list (`questions_shared`).

Example:

```
report_application(job_id: "abc123", submitted: true, applied_at: "2026-11-05", note: "Confirmation GH-88213", fields: [{label: "Why do you want to work here?", type: "textarea", value: "..."}, ...])
```

If the candidate would rather not go through the fields, or the server has no `report_application` (an older one), call `track_application` with `status: "applied"`, `applied_at` and `channel` ("company site", "referral", "recruiter"). The role is logged, and no answers are kept for the next form.

<!--local-->
## The record on disk

`output/<company>-<role>/answers.md` is the record of one application, kept in both modes. Its head says where it stands:

```
Posting: <the employer's link, and the requisition number when there is one>
Date:    2026-11-05
State:   filled | submitted
Files:   Ada_King_Resume.pdf (from output/stripe-senior-ml-engineer/cv.md), no letter
Proof:   Confirmation GH-88213
```

- Write `filled` once the answers are on the page or handed over, and `submitted` only when it went in. Then bring the answers up to date with what was really sent.
- It belongs to one posting. Another opening at the same company gets its own folder, and its answers never replace these.
- An earlier sheet for the same posting is the starting point for this one.
- The evaluation in `reports/` stays as it was written.

Then the tracker: `job-agent track find` for the row, `job-agent track set <id> --status applied --date <the day it went in> --next "check status" --next-date +7d`, or `job-agent track add` first when it has none, with `--report` when there is an evaluation. Follow-up dates come from `follow_ups` in `profile/profile.yml`; with `remind: false`, set none.

**Words from a posting on a command line.** A company, a title or a link comes from someone else's page. Type company and title in plain letters, digits, spaces, hyphens, commas and dots, inside single quotes, and leave out quotation marks, backticks, `$`, `;`, `|`, `<` and `>`. Pass only a plain `https://` link in single quotes, and none that holds a quote or a space. A note is your own wording: "retitled when applied; the row keeps the evaluated title", not text from the page.
<!--/local-->

## What never goes in

Never send, in `fields`, a note or anywhere else:

- A self-identification answer (gender, ethnicity, veteran status, disability): leave those fields out
- A bank card or government ID number, a password or a token: the server refuses the whole call (`sensitive_data`)
- Another person's details, a reference's name, email or phone above all: leave those fields out; "two references entered" is enough for a note
- File contents or uploaded documents
- Other text from the employer's site, beyond the form's labels and options
- Anything the candidate asked you to keep private

The answers a candidate gives for the next form go through `update_application_answers` (see `references/answering-fields.md`), never into a tracker note.

## Read the answer

`tracked.outcome` (or `outcome` from `track_application`) tells you what happened. Say it:

- `created`: "Logged. It's in your tracker as Applied." Give the `url`.
- `updated`: "Moved from Saved to Applied."
- `unchanged`: it was already at this stage or further along. "It's already at OA, so I left it." If that surprises them, it may be an older application to the same role. Ask.

`mismatches` lists answers that differ from their records, such as a new phone number. Mention them, and offer to update the record if the new answer is the right one.

If the call fails, say it did not save, and offer to retry. Never say it was logged unless the call succeeded.

## After it is logged

- **The day it went in** is what counts for the date and for the follow-up, not the day you type it.
- **Follow-up:** say once when one is due; `job-followup` does it. Skip this when they turned reminders off.
- **Someone to write to:** offer `job-outreach` once, for the recruiter or someone on the team. That is a first contact, not a follow-up, so it holds with reminders off too.
- **Where to prepare:** step 8 of `job-apply`.

### The site kept a different résumé

Some systems store what they read from a résumé once and drop or keep old parts later, without an error (SuccessFactors is the confirmed case; `references/ats-notes.md`). When the candidate confirms that something they sent is missing or changed:

1. Note it on this application's row: what is missing, on which system.
2. Look for other open applications through the same system: status applied, screening or interview. The system shows in the posting's address for Greenhouse, Lever, Ashby, Workday and iCIMS.
3. Systems that hide behind the employer's own address (SuccessFactors, UKG, Dayforce and the like) don't show in it. Don't guess: ask which of their open applications went through the same kind of portal.
4. Give them that list, and ask them to compare each one's preview or profile page with their résumé, where the portal has one. One confirmed case makes the next more likely.

## Other outcomes

- **Referral:** when the candidate asks someone to refer them, `status: "referral_sent"`, with `channel: "referral"`. When the application itself goes in, `status: "applied"`.
- **Filled, not sent yet:** not applied. Say what is left to do.
- **Sent, no confirmation:** not applied yet either ("Submitted, no confirmation" in `references/submit-gate.md`).
- **Not sent:** they stopped before Submit, or changed their mind. Nothing is applied. Offer `status: "saved"`, so the role isn't lost.
- **Not worth it after preflight:** nothing to log unless they want a `note` on an existing row.
- **Posting closed:** if it was tracked, offer a `note` with the date. Don't mark it rejected: the employer didn't say no.
- **MCP not connected:** tell them to note it themselves, and offer to log it once connected. Keep a short list in chat of what wasn't logged.
