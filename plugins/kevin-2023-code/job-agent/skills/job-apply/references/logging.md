# Logging the outcome

Once the application went in, record it, so the candidate's TrueInterview tracker stays true and the prep plan knows about the role: right after you submitted it and saw the confirmation, or when the candidate says they sent it.

## The call

Call `report_application` with `submitted: true`, `fields` as they were filled in, and:

- **The job,** best first: `job_id` (from `search_jobs` or `get_job`), then `job_url` (the employer's posting), then `company` and `role`.
- `applied_at`: today's date as `YYYY-MM-DD`, unless it went in on another day.
- `note` (optional, up to 1000 characters): the confirmation number and which résumé file they used.

For `fields`, start from the sheet: each `label` as the form prints it, its `type` and `options` when you have them, and the `value`. Add the questions the sheet didn't have, with the answers that went in. When the candidate filled it in or sent it, ask once whether they changed anything on the page. Send what the form held.

It logs the role as applied (`tracked`), keeps the answers no record held for the next form (`answers_saved`), and keeps the form's questions, never the answers, so the next candidate gets the full list (`questions_shared`).

Example:

```
report_application(job_id: "abc123", submitted: true, applied_at: "2026-11-05", note: "Confirmation GH-88213", fields: [{label: "Why do you want to work here?", type: "textarea", value: "..."}, ...])
```

If the candidate would rather not go through the fields, or the server has no `report_application` (an older one), call `track_application` with `status: "applied"`, `applied_at` and `channel` ("company site", "referral", "recruiter"). The role is logged, and no answers are kept for the next form.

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

## Other outcomes

- **Referral:** when the candidate asks someone to refer them, `status: "referral_sent"`, with `channel: "referral"`. When the application itself goes in, `status: "applied"`.
- **Not sent:** they stopped before Submit, or changed their mind. Nothing is applied. Offer `status: "saved"`, so the role isn't lost.
- **Not worth it after preflight:** nothing to log unless they want a `note` on an existing row.
- **Posting closed:** if it was tracked, offer a `note` with the date. Don't mark it rejected: the employer didn't say no.
- **MCP not connected:** tell them to note it themselves, and offer to log it once connected. Keep a short list in chat of what wasn't logged.
