# Filters, duplicates and the scan summary

How a found posting gets on the candidate's list or stays off it. `search_jobs` applies the filters you pass it<!--local-->, and `job-agent scan` the ones in `portals.yml`<!--/local-->; use the rules here for everything you found another way, so all sources are judged alike.

One principle runs through them: **missing data never counts against a posting.** No date, no place, no pay: it passes, marked as not stated.

## In order

1. **Do-not-apply list.** Drop those companies first, however the name is written ("Acme", "Acme, Inc."). Never assume that another company is their parent or subsidiary: ask. Say how many were dropped if they ask why something is missing.
2. **Title.** It must hold at least one of the words they target and none of the words they exclude, in any case. Words for their preferred level ("senior", "staff") move a posting up; their absence doesn't drop it.
3. **Place.** In this order:
   - a place they ruled out: dropped, also when the posting names an allowed place beside it, unless they said another place in the same posting makes it fine ("Berlin or remote");
   - no places set: everything else passes;
   - places set: one of them must match. A suburb counts as its metro area for a place they want ("Round Rock, TX" is Austin), never for one they ruled out;
   - no place on the posting: passes, marked "place not stated". When they work a single region and the source never gives a place, this lets everything through: offer to leave such postings out for that source.
4. **Age.** Only when they set a limit, and only for a posting with a date older than it. The limit applies to every source, an employer's own board included. An old date is no evidence that a role is closed (some stay open for months): to see those, widen the limit and check each one before applying.
5. **Must-haves in the text**, when you have it: years asked well above theirs, sponsorship refused, a country they can't work in. Label the posting rather than drop it, unless they asked you to drop these: triage decides.

## Dates: when it was posted and when you saw it

- The posted date is the employer's. The day you first saw a posting is not, and never stands in for it.
- "Nothing older than a week": `posted_within_days`<!--local-->, or `job-agent scan --days 7`<!--/local-->. For regular checks, make the window a little wider than the gap between them: checking weekly, look back 10 days, so a skipped check loses nothing.
- Between two dates ("posted from the 17th to the 20th"): search with a window that reaches back far enough, then keep the postings dated in that range, both days included.
- Several limits at once: the newest one decides.
- Undated postings pass every date limit: list them apart as "no date". When you stop paging a board early because the postings have become too old, undated ones further down are missed: say so, or read to the end when they matter.
- "30+ days ago" is a minimum, not an age.

## Has it been seen before?

Compare each new posting with the roles they track (`list_applications`), the to-apply list (`get_shortlist`) and this batch<!--local-->; locally with `job-agent track find "<company>"`, `job-agent list --all` and `data/pipeline.md`<!--/local-->.

- **The same link** is the same posting. Ignore tracking parameters, anything after `#` that doesn't name a job, a slash at the end, and upper or lower case. A link that only starts the same is another posting.
- **The same company and role**, found under another link: usually the same job. Company names match without their legal form. Not the same when the requisition or job numbers differ, or the employer's own links differ. A job board's link that differs proves nothing, since boards list one job under their own numbers.
- **The same job in several cities**: one row, naming the cities, unless where it is decides whether they can take it (work authorization, an office to be near). Then keep the cities apart, or you may keep only the one they can't work in.
- **The same job in several languages**: keep the version in the language they apply in.
- **What a filter dropped was not seen.** When they change a filter, a posting left out under the old one comes back. A role that closed, that they skipped or that they applied to stays away. A role they last saw long ago and that is up again is worth a line ("open again since November").

<!--local-->
Search these files for the company or link; don't read them whole. `data/pipeline.md` and the scan history grow with every scan. `job-agent scan` already leaves out what is in its history, the tracker and the to-apply list.
<!--/local-->

## The same job from an agency and the employer

An agency may post an employer's job with the name removed. The links and companies differ, so the checks above miss it, but agencies rarely rewrite the requirements.

- Compare descriptions when two postings in the last 90 days share a title or an unusual requirement. Nearly the same text under a different company: flag the pair. A posting with no text to compare gets no flag.
- It is a warning; drop nothing. Tell the candidate: "Nearly the same text as <company>'s own posting: probably the same job through an agency."
- **Apply through one channel only.** Two submissions for one job can hurt them with both. Usually the employer's own posting; theirs to choose.

## Adding what passed

Triage it (`references/triage.md`), then on their word put the keeps on the to-apply list or save them.<!--local--> A posting you found yourself also gets a line in `data/pipeline.md`, under a `## Search <date>` heading, in the scan's own form: `- [ ] **Company** — [Role](link) · place · posted <date>`. Leave out what you don't know.<!--/local-->

## The summary

Counts first, then the new roles, then what needs them:

```text
Scan, 2026-12-01
Sources read: 14 companies, 3 searches (not read: Acme, timed out)
Found: 212 · off target by title or place: 171 · seen before: 24 · closed: 6 · couldn't confirm: 3
New: 8

PASS  Company · Role · place · posted 2 days ago · link
...
```

- The numbers add up. Say "couldn't confirm" apart from "closed".
- List the links that moved and the companies you couldn't read, with what would fix each.
- End with one next step: which roles to evaluate now.
