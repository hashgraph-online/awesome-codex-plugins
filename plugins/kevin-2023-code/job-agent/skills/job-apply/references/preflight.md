# Preflight

Run before you prepare any answers. It takes a minute, and it saves the candidate from spending an evening on a closed role, or applying twice.

## 1. Is it still open?

When `form.source` is `employer_form`, `prepare_application` read the employer's own live form, and a gone posting comes back as `go_no_go` `no_go`: nothing to ask. Otherwise, if you have a tool that reads web pages, you may read the employer's posting (reading is fine, the form stays theirs); if not, carry on, and the candidate tells you if the page says it is closed.

- **Open:** the title, the job text and an Apply path are all there. Apply inside a frame or a pop-up counts: a page that looks empty may hold the posting in its frame.
- **Moved:** it leads to another address. Look at the page there: the same role at the same company is open (a re-posted role gets a new number), and another role leaves this one unclear.
- **Closed:** the page says so about this posting ("no longer accepting applications"), a 404 or 410, or a redirect to the general careers or search page. Tell the candidate. If it was tracked, offer a `note` on the row.
- **Behind a wall:** a sign-in, "join to view", "access denied" or a check for robots is not the posting, and doesn't say whether it is open. Ask for the posting's text or the employer's own link. When you hold both already, the wall is only the application's sign-in: go on, and that step is the candidate's.
- **Unclear:** say what you saw and ask. Don't draft against a page nobody has confirmed.

A `get_job` row can be up to a few hours stale. The employer's page is the answer.

## 2. Is this a duplicate?

`prepare_application` reads the tracker and says `already_tracked` when the role is in it: no separate call.

- **Already applied:** give the status and date, and ask whether they mean a different role. Reapplying to the same requisition usually hurts.
- **Rejected recently:** warn them once. Some employers have a waiting period. It is their call.
- **Through a recruiter or a referral already:** ask which channel owns this. A second submission from another channel can cause trouble with both.
- **Saved:** good, you have the `application_id`. Use it below.

If the tracker could not be read, the answer says so. Don't read a failure as "not a duplicate".

## 3. Is it worth it?

Score the role only if the candidate asks: `match_resume_to_job` with `job_id` or `application_id`, or, for a posting outside the catalog, the page's text as `job_description` (the server fetches no pages). It spends AI allowance. `go_no_go` already weighs what decides most applications.

Show the percentage, the band and the top gaps in two lines. In a weak band, recommend skipping and say why. If they want to go ahead, go ahead without arguing.

If `eligibility[]` on `get_job` contains something they can't meet, raise it first. It usually decides the whole thing.

## 4. Is it the role they meant?

Compare what the posting says with what they asked for.

- **Different company or title:** stop and ask. Links get recycled.
- **Staffing agency, or the end employer isn't named:** say so. Ask whether they want to apply through an agency.
- **Location or work mode differs from what they said:** mention it.

## 5. Knock-out questions

Questions that can end the application by themselves (work authorization and sponsorship, location and in-office days, a clearance, citizenship or export control, minimum experience or a degree, salary, start date, having worked there before) come back from `prepare_application` filled from what the candidate saved, from a default, or as `ask_candidate`. Use the filled ones as given, and ask the open ones with the rest, in one message. Don't assume any of them from the résumé. If an honest answer disqualifies them, tell them plainly before they spend the time. Never suggest a dishonest one.

## Output

Keep it short:

> Stripe, Senior ML Engineer. Open as of now. Not in your tracker. Two things I need from you: do you need sponsorship, and what number do you want for salary?
