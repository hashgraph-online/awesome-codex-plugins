# Review method

How the literature review is planned, logged, screened and written. Paths in this file are relative to the `literature-review` skill folder. The thresholds are this plugin's own rules of thumb. Citing rules are in `../paper-search/references/citation-rules.md`, and prices in `../paper-search/references/price-table.md`.

## What it is, and what it is not

It is a **rapid, structured overview of a capped search**, with a log that lets someone repeat it. It is **not a systematic review**. Always say so, for these reasons: every search has a row cap, screening is done by one AI agent from titles and abstracts, full texts are not read, study quality and risk of bias are not assessed, and no protocol was registered. If the user needs a systematic review, offer this as a first scoping step and suggest a librarian and the reporting standard their field uses.

## 1. Fix the plan before the first run

Write these down and show them with the cost:

- **Question** in one sentence.
- **Queries**: one main query and, if the topic has common synonyms, one variant. Keep them short.
- **Sources and caps** (table below).
- **Limits**: years, work types, languages.
- **Inclusion rules**: two to four checks a title and abstract can answer, for example "studies adults", "reports measured sleep". Write exclusion rules the same way.

Do not change the rules after seeing the results. If a rule must change, log the change and the reason, and screen every row again.

| Plan | Runs | Rows | Cost |
|---|---|---|---|
| Standard | OpenAlex 40, Semantic Scholar 40 | up to 80 | about USD 0.21 |
| Wide | Standard, Google Scholar 20, reference lists of 2 key papers at 25 each | up to 150 | about USD 0.47 |

Optional extras: NASA reports 25 (about USD 0.06) for aerospace topics, DOAB books 20 (about USD 0.19) for the humanities and social sciences, OpenCitations counts for up to 10 shortlisted DOIs (about USD 0.05).

- OpenAlex: `sort: "relevance"`, `responseFormat: "detailed"`. Send `hasAbstract: true`, and log it as a limit, because it hides works OpenAlex has no abstract for (often books).
- Semantic Scholar: `searchPapers` with the same years.
- Reference lists: Semantic Scholar `getReferences` for the two included papers that fit the question best. Older work found this way is marked "found through references".

## 2. Log every search

One line per run, including runs that failed or returned nothing:

| # | Date and time (zone) | Source | Actor | Exact input (JSON) | Rows returned | Stop reason or status |
|---|---|---|---|---|---|---|

The input JSON goes into the report in full. Anyone with an Apify account can then repeat the search. Results can change, because the indexes change.

## 3. Count every step

| Step | Count |
|---|---|
| Rows returned, per source | |
| Duplicates merged (by DOI; by title and year) | |
| Unique works screened | |
| Excluded, per rule | |
| Included | |
| Included with abstract / snippet only / title only | |

The numbers must add up: unique works = excluded + included.

## 4. Screen

- Judge each unique work against the rules from its title and abstract. When the text does not settle it, mark it "unclear" and list it apart; count it as excluded for "not enough information".
- A work with only a Google Scholar snippet can be included as "snippet only". It cannot carry a finding.
- A work OpenAlex marks as retracted is excluded and listed by name.
- Never exclude a work because its result disagrees with the others.

## 5. Write

- Group the included works into three to six themes that come from the abstracts.
- Every sentence that reports a finding ends with the number of its work, `[4]`. No number, no claim.
- Word findings as the abstract does: "reports", "found in a sample of 120 students". Do not turn an association into a cause.
- Say where works disagree, and what the abstracts leave open.
- Under 10 included works, say the evidence found is thin. Do not write "the literature shows".
- Gaps are gaps **in this search**: "none of the 23 included abstracts reports ...", not "no research exists".

## Report file

`lit-review-<topic>-<YYYY-MM-DD>.md`, in this order:

1. Title, question, date, and the line: "Rapid overview of a capped search, not a systematic review. Based on abstracts; full texts were not read."
2. Summary: three to six sentences with work numbers.
3. Method: sources, limits, inclusion and exclusion rules.
4. Counts table.
5. Findings by theme.
6. Disagreements and gaps in this search.
7. Included works, numbered: authors, year, title, venue, DOI or link, open copy, what was read, citation count with source and date.
8. Excluded works that were close, with the reason. Retracted works.
9. Search log.
10. Limits, fetched times and Apify cost.

`lit-review-<topic>-<YYYY-MM-DD>.csv` holds every unique work, with the columns of `../paper-search/references/record-format.md` plus `decision` (`included`, `excluded`, `unclear`) and `reason`.

A later review of the same question reuses the logged inputs and adds a "New since <date>" section: works, by DOI, that were not in the earlier CSV.
