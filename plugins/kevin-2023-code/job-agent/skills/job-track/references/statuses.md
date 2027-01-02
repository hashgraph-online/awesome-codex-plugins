# Statuses, rows and their details

What each stage means, which status holds it, and the cases that make a tracker wrong: agencies, twin titles, dates, pay, imports and long silences.

## What each stage means

| Stage | It means | TrueInterview | Local |
| --- | --- | --- | --- |
| Evaluated, undecided | They read it closely and haven't decided or applied | `saved` | `evaluated` |
| Ready, not sent | The documents or form are prepared | `prepared` | `evaluated`, with the next step |
| Pitched, no posting | A role they proposed (`job-pitch`). Nothing was applied to, so an answer to the pitch goes in the note and the status stays; it moves to applied once they submit an application, or to interview if the company opens a process | `saved` | `evaluated` |
| Asked for a referral | Someone was asked; the application isn't in yet | `referral_sent` | `evaluated`, with a note |
| Applied | The application went in | `applied` | `applied` |
| Answered, no interview yet | A person replied: a question, "we'll be in touch" | stays `applied`, with a dated note | `applied` with a note; `screen` once a first call is set |
| Assessment | An online test, a take-home or a recorded interview is open | `oa` | `screen` |
| Interviewing | An interview is set or has happened | `interview`, with `interview_round` | `interview` |
| Offer | An offer was made, in writing or not | `offer` | `offer` |
| Hired | They accepted | stays `offer`, note "Accepted" | stays `offer`, note "Accepted" |
| Rejected | The employer said no | `rejected` | `rejected` |
| Ended by them | Withdrew, or turned an offer down | stays, with a note | `withdrawn` |
| Closed under them | The posting came down before an answer | stays, with a note | `skipped` if never applied to; otherwise stays, with a note |
| Silent | No answer past the follow-ups | stays, with a note | `ghosted` |
| Not for them | They decided not to apply | `skip_job` | `skipped` |

An assessment is not an interview: keep the two apart, because they have different follow-up times and different preparation.

## Finding the row

- **Ask for as little as answers the question.** `list_applications` with a `status`<!--local-->; locally `job-agent track list --status applied`, `--company acme`, or `job-agent track find`<!--/local-->. Read every page only when they ask for all rows or a count needs them, and show a long list as counts plus the rows that matter.
- Two rows could be meant: show both and ask. Never pick one because the company matches.
- **The day it happened, not the day you heard.** "They replied on Tuesday" is Tuesday's date in the note. "Last week" names no day: ask for it, or write "week of 2026-11-16, day unknown"; never pick one.
- A role they applied to on their own, or a rejection for a role never tracked: add it with the company, title, status and date they give. Ask for what is missing. It has no grade: leave that empty, never fill one in afterwards.
<!--local-->
- They want it as a spreadsheet: `data/applications.tsv` opens in Excel, Numbers or Google Sheets as it is.
<!--/local-->

## One opening, one row

- **The posting's link decides first.** Two different links on the employer's own site or job board are two openings, even under one title. A job site's link (LinkedIn, Indeed, Glassdoor, ZipRecruiter) differs for the same job, so that alone proves nothing; two different job numbers on the same site do.
- **Twin titles at one company** (a second requisition, another team, another level): write the requisition or job number in the note of both rows ("Req JR-10423"). It is the only thing that still tells them apart in three months.
- One posting in two languages is one opening: the row keeps the version they applied through.
- **The posted date** goes in the note only when the posting states it ("posted 2026-08-07"). It says how old the opening is and is never counted as a contact with the company.

## Applied through an agency

- Company is the employer; the note names the agency and the person ("via Hays, Dana Lee"). With TrueInterview, a new row's `channel` can say "agency: Hays". Ask which agency it came through: never infer it from the posting's wording. A direct application says nothing.
- **The employer isn't named yet**: the company is `Unknown (via Hays)`, and the note holds what sets it apart ("fintech, Leeds, backend"). Never guess the name, and don't put the agency down as the employer.
- **The name comes out** ("the Hays role is Barclays"): on their word,
  1. put the name on the row. `track_application` can't rename a row, so add a note with the name and the date, and say the title line on their board stays as it was<!--local-->; locally, change that one row's company in `data/applications.tsv`, keep its number, and add a dated note<!--/local-->;
  2. add the name to the documents kept for the role, without renaming files that other notes point to;
  3. look for the same company and role elsewhere in the tracker, applied to directly or through another agency. Found: tell them at once and clearly. Both applications really happened, so never merge the rows; they decide which channel speaks for them.
- This check comes after the fact. The one that prevents a double application comes before they let an agency submit them: ask which company it is, and check the tracker.

## Pay that was said

Every confirmed figure goes in the note as a new dated line. An earlier one is never edited, so the history stays readable.

| Kind | Where it came from | Trust |
| --- | --- | --- |
| Offered | A signed contract | Highest |
| Offered | An offer letter | High |
| Offered | A recruiter, spoken or by message | Medium |
| Advertised | The posting | As stated |
| Advertised | A salary site or an aggregator's estimate | Lowest: mark it "unverified" |
| **Said by the candidate** | A figure they gave: to whom, at which round | Kept so a later round doesn't contradict it |

"2026-11-20: 84k EUR base, recruiter (Dana), by phone". Write currency, period and base or total as they were said, and never convert or complete one. Then give one line of comparison: advertised, offered, wanted. The view over all roles: `job-insights`.

## Assessments

Note, when they get one: the platform, the subject, the deadline **with its time zone**, what to hand in (a link, a file, a video) and where the instructions are. When it is done: the day and time, and what proves it arrived ("a thank-you page, no email"). A pass mark and score only when both were stated. A deadline within 48 hours with nothing handed in comes first in any answer about their search. If the test itself was badly out of date, note that too. You remind; they do and submit the test.

## Bringing in another tracker

They kept a list in another tool or a spreadsheet: ask for a CSV export.

1. Match the columns by name: company and role are needed; status, date, link, place and notes when present. Say which column you read for what, and which you leave out.
2. Translate the stages: "Interviewing" is interview; "Negotiating" is offer; "Not selected" is rejected; "No response", "Withdrawn" and "Archived" are ended without a no (above); an empty one is applied. Saved, wishlist, bookmarked and "applying" were never sent: list them apart, as roles to save. A stage you can't place: ask.
3. Dates: a day above 12 anywhere in the file, or dates with dots, shows the day comes first. When nothing shows it (`03/04/2026`), ask once for the whole file. A row without a readable date gets "no date in the source", never a made-up one.
4. Skip rows already tracked and repeats inside the file; a row without a company or title is left out and named.
5. **Show the counts and the rows to be added first**, and write only after their yes. Then `track_application` for each<!--local-->, or `job-agent track add` with `--date` locally<!--/local-->, with "imported from <file>" in the note. A later import adds only what is new.

## Closing long-silent applications together

Many `applied` rows nobody will answer make every number look worse than it is. Offer this when there are many, or when they ask. Don't go through them one at a time.

1. Collect the rows still at `applied` whose last event is **more than 60 days** ago (their number wins).
2. Leave out, with the reason: a company they are interviewing with, a row that moved past applied at any time, a follow-up in the last 60 days or one still planned, a row they reopened before, and any row you can't tell from its twin.
3. Show the count, a sample and the ones left out. Write nothing yet.
4. After their yes, add the same words to each: "no response, closed 2026-12-01 after 74 days".<!--local--> Locally also `job-agent track set <id> <id> … --status ghosted --next-date`.<!--/local--> On TrueInterview only `rejected` takes a row off the active board, and it counts as the employer's no: say so, and let them choose between that and the note alone.
5. A reply that comes later reopens the row on their word.

## A company that never answers

Before they spend another evening on a company, say what the record holds, in the past tense: "Two applications, no answer to either; the last one 34 days ago." An answer of any kind, a rejection too, counts as answered. An application younger than 28 days is waiting, not silent, and one older than a year says little about today. Give the ordinary reasons with it: a full inbox, a search that reopened, an answer they didn't log. Ask whether one came. Never call it ghosting, a red flag or a verdict on the company, and never use it to talk them out of applying.

## When their record changes

After their résumé, targets or proof points changed, roles they evaluated earlier and haven't applied to may read differently. List those, with what changed, and evaluate again only the ones they pick (`job-evaluate`). Never adjust a grade by hand.
