# From their answers to a search

How to turn what the candidate says about roles, places and experience into a search that shows the right postings and hides none by accident. A posting a filter hides is a job they never see, while one let through costs a glance: in doubt, let it through and say so.

## Titles

- **Wanted**: the target roles and their common variants, each as the shortest phrase that still names the family of roles ("site reliability", not "Senior Site Reliability Engineer II"). A broad word floods the results: "solutions architect", never "architect" alone. More names for the same work: `job-insights`.
- **Ruled out**: only titles they ruled out in their own words, next to the usual exclusions for their level (intern and working-student titles for someone experienced). Never exclude a word a wanted title contains.
- Save the wanted roles, the main one first, with `update_job_search`. Titles they rule out are a `constraints` note (`save_context_note`).

## Places

Ask one question: "Which country or cities can you work in, and would you take remote roles open to people in your region?"

| They say | Save |
| --- | --- |
| A country ("anywhere in Canada") | The country. Add its main cities where a posting may name only the city |
| Cities ("Berlin or Munich") | The cities, without the country: the country would let in every city in it |
| "Remote in the US" | Remote, with the country it must be open in |
| Yes to remote in their region | Remote, plus the names postings use for that region. In a European country: Europe, EMEA, EU, European Union, Worldwide, Global. Elsewhere: Worldwide and Global; a wider region (APAC, LATAM, North America) only when they confirm they can be hired across it |
| On-site or hybrid only | The places, and no remote |
| Anywhere, or would rather not filter | No place at all |

- "Remote" and "hybrid" are ways of working, not places. Remote with no country admits every country, so ask where they may be hired from.
- A posting that says only "Remote", or names no place, can't be checked against a country. Say so once: some of those will turn out to be closed to them, and the evaluation catches it.
- Never infer a right to work from where they live. That is its own question.

## Age of postings

Postings older than 30 to 45 days are often filled or evergreen, so a limit helps. Tell them it also hides roles a company has left open for a long time on its own board, and remove the limit only when they ask for older postings.

## Experience

Years of professional experience is optional. When they give it, ask two things: how far above it they would stretch (one year when they have no view), and whether a posting past that should be marked or dropped. Marking is the default: a wrong drop silently costs a real job, a wrong label costs one glance. Save the answer as a `preferences` note.

It applies to a minimum the posting's text states clearly. A vague line, a range that starts within reach, or a posting you couldn't read stays unmarked. It is separate from the level in the title.

## Length of the résumé

With under two years of work, or targets at entry level, ask whether every résumé should fit one page, and whether a longer one should be cut or only pointed out. Save a yes as a `preferences` note. Never set it unasked: with no answer, two pages are fine.

<!--local-->
## The scan's filters

`job-agent scan` reads the same choices from `portals.yml`. `job-agent init` creates it with the example person's words: replace every one of `filters.title_include` and `filters.locations` with this candidate's, and take out example companies they don't want to watch. The usual `title_exclude` entries stay when they fit the level; add the titles they ruled out and never swap the list for a shorter one without showing it.

"Backend or platform, remote in the US, or New York":

```yaml
filters:
  title_include: [backend, platform engineer, site reliability]
  title_exclude: [intern, sales, recruiter]
  locations: ["Remote, United States", new york]
  max_age_days: 30
```

- A country covers its states and cities, and "Remote, Germany" also passes a posting open to a region Germany is in, such as "Remote - EMEA", so the scan needs no list of region names.
- `locations: []` means anywhere, and an empty `title_include` matches every posting on every board: never leave that one empty.
- `max_age_days` applies only to postings with a date. 0 removes the limit.
- On a redo, show the file as it is, name each line and each company the change drops, copy it beside itself, and write only after a yes. A list of companies they built stays unless they say otherwise.
<!--/local-->
