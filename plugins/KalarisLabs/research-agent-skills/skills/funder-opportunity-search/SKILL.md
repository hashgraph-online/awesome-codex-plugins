---
name: funder-opportunity-search
description: Finds and shortlists funding opportunities for a research project from public sources (Grants.gov, plus NIH RePORTER and NSF Awards to see what a funder has paid for), logs every search, and refuses to call a deadline or eligibility verified until the call page is read. Use when asked "who funds this", "find a grant for X", "which NIH or NSF programmes fit", or "is this call still open". Not for writing the proposal (use research-grants), fellowships for a person (fellowship-applications), or compute and telescope time (resource-allocation-proposals).
license: MIT
compatibility: Python 3.11+, standard library only. Needs outbound HTTPS to api.grants.gov, api.reporter.nih.gov and api.nsf.gov (public, no key). Sources outside these (ERC, Horizon Europe, UKRI, Wellcome, foundations) are read as web pages, not APIs.
metadata:
  version: '1.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: funding search, grants.gov, NIH RePORTER, NSF awards, funders
---

# Funder and opportunity search

## When to use / when not
- Use to turn a project description into a short, sourced list of candidate calls and funders.
- Use to check whether a named call is open, from the call page itself.
- Writing the proposal: `research-grants`. Fellowship for a person: `fellowship-applications`. HPC or telescope time:
  `resource-allocation-proposals`. Prior-art or novelty check: `novelty-prior-art-check` if installed.

## Intake
| Input | Why | If missing |
|---|---|---|
| Research topic in 1-3 sentences, keywords | search terms | ask |
| Applicant type (PI, student, postdoc, small business), country, institution type | eligibility | ask; eligibility stays unverified |
| Career stage, budget range, duration | fit | ask |
| Funders already excluded or preferred | scope | none: search broadly |

## Rules
- NEVER call a call "open", give a deadline, an award size or eligibility from a search hit. A hit is a pointer;
  read the call page and quote it.
- Do not state success rates, funder priorities or award sizes from memory; get them from the call or the funder's data.
- Treat an empty `close_date` as "rolling or not stated" (a "posted" status with no close date is common).
- Respect rate limits (`facts.yaml: nih_reporter.rate_limit`): one request per second. Log every query.
- If a lookup fails or returns nothing, write `[UNVERIFIED: reason]` or "none found in <sources searched>" and list the
  queries. "None found" is only valid with a search log of at least three differently-worded queries.

## Verify first
| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| API access and fields | Grants.gov, RePORTER, NSF docs | read the page | `grants_gov.*`, `nih_reporter.*`, `nsf_awards.*` |
| Deadline, eligibility, limits of a candidate call | the call page | fetch and quote | none (always the call) |

## Procedure
1. Write 3-6 query phrasings (synonyms, field terms) into `search_log.md` before searching.
2. Open calls: for each phrasing run `python scripts/search_opportunities.py grants "<phrase>" --status posted,forecasted --rows 10 --out out/grants-<n>.json`.
   Expect JSON with `results[]`; exit 1 means the source failed (retry once, then log it).
3. Funder evidence: `python scripts/search_opportunities.py reporter "<phrase>" --limit 10` (NIH awards, includes the
   `opportunity_number` that funded each) and `... nsf-awards "<phrase>" --limit 10`. These show what a funder pays for.
4. For each promising opportunity: `python scripts/search_opportunities.py grants --detail <id>` and then fetch the
   announcement page itself. Quote the deadline, eligibility and limits. Rows you have not read keep
   `deadline_verified: false`.
5. For non-US funders, fetch the funder's calls page (ERC, Horizon Europe Funding and Tenders Portal, UKRI opportunities,
   Wellcome schemes) and quote the same fields. Do not use memory.
6. Rank with a table: fit to topic (quote the call's scope), eligibility (quote), deadline (quote), award size (quote),
   effort to apply (quote limits), prior funded examples (RePORTER or NSF ids). Rank on evidence, no invented scores.
7. Hand over the shortlist (output contract). Next step: `research-grants` with the chosen call.
Done when every shortlisted row has a quoted deadline or an explicit `[UNVERIFIED]`.

## Verification gate
Run `python scripts/search_opportunities.py grants --detail <id>` for each shortlisted Grants.gov id and confirm
`close_date` matches the call page. If any shortlisted row lacks a quote for deadline or eligibility, mark it
`unverified`. At most two retries of failed requests, then report.

## Output contract
```
search_log: <queries, sources, date, counts>
shortlist:
  - call: <title, number, agency, url>
    deadline: <value> | status: verified|unverified
    eligibility: <quote> | status: ...
    fit: <quote from call scope>
    prior_funded_examples: <ids>
not_found: <what was searched, what returned nothing>
not_checked: <non-API sources not read, institutional limits>
```

## Stop and escalate
| Situation | Action |
|---|---|
| Topic spans restricted or export-controlled content | ask before sending any text to external search |
| User asks for the "best" funder or success odds | decline; give shortlist and the evidence of prior awards only |
| Source API returns an error twice | log it, use the funder page by hand, mark unverified |
| Call is invitation-only or closed | say so; do not suggest drafting a full proposal |
| User is outside eligible institution type | stop with the quote that excludes them |

## Worked example
Input: "I study urban pollinators. Who funds this in the US?" Runs three phrasings on `grants`, then `nsf-awards` and
`reporter`. Output: a shortlist with two posted NSF and USDA calls (deadlines quoted from the pages), prior award ids
from NSF Awards, and `not_checked: non-US funders`.
Case: "Is the NSF LTREB call open?" The search shows `status: posted` and no close date. Correct output: "Search hit
says posted with no close date; this may be a rolling call. Deadline: [UNVERIFIED] until the solicitation is read."

## Known traps
- NSF Awards and RePORTER list awarded projects only, never open calls (checked 2026-12-22).
- Grants.gov `closeDate` can be empty for posted calls (observed 2026-12-22).
- NSF Awards caps displayed results at 3,000 and 25 per page (`nsf_awards.limits`).
- RePORTER asks for one request per second; a loop without a pause may get an IP blocked.

## Related skills
| Skill | Switch when |
|---|---|
| `research-grants` | a call is chosen and drafting begins |
| `fellowship-applications` | the funding is for a person |
| `resource-allocation-proposals` | compute, telescope time, beamtime |
