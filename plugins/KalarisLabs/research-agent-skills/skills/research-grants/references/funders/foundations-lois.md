# Private foundations: letters of inquiry (LOIs) and proposals

Read before step 3 for foundations (for example Sloan, Simons, Moore, Gates, CZI, Packard, Templeton, HHMI).
`facts.yaml` holds no foundation limits; fetch each programme page. Formats vary widely and many are invitation-only.

## Fetch
The programme page and any FAQ. Record: open call or invitation only; eligibility; LOI limits; full-proposal format;
budget limits and overhead rules; review stages and decision timeline.

## Decision table
| Finding | Action |
|---|---|
| Programme is invitation-only and the user has no invitation | stop: say so, suggest contacting the programme officer; do not draft a full proposal |
| Programme accepts open LOIs | draft the LOI (1-3 pages is common; use the page's number) |
| Programme page has no limit | `status: unverified`; ask the user for the limit or to ask the officer |

## LOI contract (`types/` has the shared section contracts)
| Block | Content | Source of content |
|---|---|---|
| Problem and gap | what is not known or not possible | verified citations only |
| Approach | what you will do, with aims | user |
| Why now / evidence | preliminary results | user data |
| Fit | quote the programme's own text and map each priority to a project element | fetched page |
| Team and budget | headline amount and duration | user |

## AI policy
Foundation AI policies differ; some prohibit AI in applications. Read the page and put the quote in `ai_policy`;
if no policy is stated, `mode: assist` and ask the user to confirm.

## Traps
- "Fit" paragraphs that paraphrase priorities from memory. Quote the current programme text.
- Overstating relationships with the programme officer; do not write contact history the user has not given.
