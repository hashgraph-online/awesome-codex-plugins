# Preflight

A minute before the first answer. It saves an application to a closed role, a second one to the same role, and answers written for another job. Two things stop an application here: it already went in, or the posting is closed. A company the candidate said never to apply to is not picked in the first place. Everything else is worth knowing, goes in the summary, and stops nothing.

Connected: `prepare_application` does most of this (`already_tracked`, `go_no_go`, `steps`).

## 1. Did they apply already?

A role is one role, however many times it is listed: on the employer's page, on a job board, through an agency, through a referral. It gets one application.

`prepare_application` reads the tracker and says `already_tracked` when this posting is in it. The same job under another link isn't found that way, so look at the company's other rows too (`list_applications`)<!--local-->; locally, `job-agent track find` with the company and `job-agent list --all`<!--/local-->. The same job is the same employer with the same title and place, the same requisition number, or the same text under an agency's name.

- **It went in,** through any listing or channel, an agency or a referral included: don't send a second one. Give the status and date.
- **Submitted, no confirmation shown:** treat it as gone in until the candidate says it did not. It stands on the to-apply list with that note; a role without a `job_id` stands in the tracker as `prepared`<!--local--> and on `job-agent list --all`<!--/local--> (`references/submit-gate.md`).
- **Saved:** good, you have the `application_id`.
- **Another opening at the same company** is a new application.

Worth a line in the summary, and no reason to wait:

- a possible repost of one they applied to (same title and company, new requisition number, weeks later), or a recent rejection there;
- an agency that doesn't name the employer: which one, so that the candidate can ask who it is. When its text matches a role that went in, it is that role;
- several earlier applications to the company: Workday and some others keep the whole history, so a look at the profile in that portal is worth it when older versions of the résumé went in.

## 2. Is it still open?

When `form.source` is `employer_form`, `prepare_application` read the employer's own live form, and a gone posting comes back as `go_no_go` `no_go`. Otherwise, and when `hiring` is `unknown` or `maybe_stopped`, look at the employer's page.<!--local--> `job-agent check '<url>'` asks the employer's job system first.<!--/local-->

- **Open:** a title, the job text or the form's fields, and an Apply path. Apply inside a frame or a pop-up counts: a page that looks empty may hold the posting in its frame.
- **Moved:** the same role at the same company under a new number is open; go on from there.
- **Closed:** the page says so about this posting ("no longer accepting applications"), a 404 or 410, or a redirect to the general careers or search page. Kind `closed`.
- **A Workday link ending in `/apply` that shows "page doesn't exist"** often belongs to an open posting. Take off `/apply` and everything after the `?`, and open that address.
- **A sign-in page** doesn't say whether the job is open. The same role on the employer's own careers site often does.
- **Only pasted questions or a screenshot:** go on, and say that you couldn't see the posting.

A `get_job` row can be up to a few hours stale. The employer's page is the answer. More on reading a page: `job-evaluate`'s `references/liveness.md`. With several roles, check them all in one pass before the first form.

## 3. Is it the posting your papers are for?

A tailored résumé, an evaluation and earlier answers fit the posting they were written for.

- **The same employer**, whatever its capitals: a subsidiary, a brand, a new name or an agency posting for that client can be the same one.
- **The same posting**, by link or requisition number. The form often sits on another site than the posting, so a change of address alone means nothing. A retitled posting is still the same one: adapt the answers to the new title.
- **Another opening:** use the résumé and answers that fit this one, not those of the other role.
- Pressing Apply can lead to another system or a neighbouring role, so glance at the company and title again once the form is open.

## 4. Is it worth it?

A role the candidate named, added or approved is their yes: go ahead. A match check is there when they ask or you are unsure: `match_resume_to_job` with `job_id` or `application_id`, or, for a posting outside the catalog, the page's text as `job_description` (the server fetches no pages). Show the percentage, the band and the top gaps in two lines.
