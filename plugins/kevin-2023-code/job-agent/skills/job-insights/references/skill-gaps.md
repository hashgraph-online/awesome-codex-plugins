# From many evaluations to a learning order

What should they learn, and in what order? The answer comes from the roles they evaluated. It needs at least 5 scored roles; with fewer, say so and stop, or read one posting's gaps instead (last section).

## The gap map

1. Collect every skill marked missing or partial, counted **once per role**. Write one name per skill ("Postgres" and "PostgreSQL" are one). Match whole names: "Go" is not in "MongoDB", "Java" is not "JavaScript", "SQL" is not "PostgreSQL".
2. Take out every skill the résumé or saved answers show. Keep them in a separate list: "on your résumé already". If one really is a gap because the résumé overstates it, correct the résumé, not the map.
3. Take out names that are employers, not skills.
4. Count, per skill: roles that name it, and **low-fit roles** that name it, those under grade B (70).
5. Give it a tier:

| Tier | Rule |
| --- | --- |
| **Critical** | In at least half of the low-fit roles, and at least 3 of them |
| **High** | In at least 30%, and at least 2 |
| **Medium** | In at least 2 |
| **Low** | The rest |

Within a tier, order by weight: for each role that names the skill, add 100 minus its score, since a role scored 42 says more about gaps than one scored 90. Then use how often the posting called it critical or high.

Always say the numbers: "Kubernetes: named in 4 of 9 low-fit roles, critical in 3". Never a bare ranking. Say how many roles had a requirements table and how many had none.

## What blocked their last passes

A second list, from the last 20 roles they passed over or withdrew: each critical or high requirement marked missing or partial that shows up in at least two, five at most, the most frequent first. Here a skill on the résumé does count, because "partial" on it means the evidence is thin, and so do requirements that aren't tools: people management, pre-sales, a clearance, a doctorate.

For each: in how many of those passes, how many of them were close calls (grade C or better), and one of two answers:

- **Learn it**: mostly missing.
- **Show it**: partial at least as often as missing. They may have it and the résumé doesn't prove it (`job-profile`, `job-tailor`).

## What a skill list can't see

Read the gaps in the lowest-scored roles for four other kinds: **domain** (healthcare data, payments compliance), **experience** (leading people, dealing with stakeholders), **tooling** outside the usual names, **credentials**. Label each "my reading", never with a count. Don't repeat one from the map or contradict the list of skills they have. Unsure? Leave this part out and say so.

## The learning plan

For every critical and high gap, and for medium ones only when there are fewer than 5 gaps in all. Interview topics go to practice first: the skill's `practice_url`, `search_questions`, `get_prep_plan`. For the others, with a search tool:

1. **Two or three resources each**, free first, each with a name, a link and one line on why this one. Every one comes from a search you ran now, with the current year in the query ("learn Kubernetes free course 2026"). At most 2 searches a gap and about 12 in all.
2. **Open every link before listing it**: it loads, the title is no error page, the page has real content and is the resource it claims to be. An empty page or a redirect elsewhere is out.
3. **No free one found**: say so. Never slip in a paid one as if it were the best you found; list it, marked paid.
4. **Study direction**: start from the nearest thing they already do. "You ship FastAPI services: start by deploying one on Kubernetes, not with container basics."
5. **Effort** (hours, days, weeks) only from the length the resource states. None stated, none given.
6. **Order**: what others depend on first, quick wins early. Docker before Kubernetes, a two-hour primer before a six-week course.

No search tool, or weak results: leave the plan out with one line saying why. The gap map and the order stand on their own, and no resource ever comes from memory. Whether one resource is worth their time is `job-learn`'s question.

## The report

```markdown
# Skill gaps: <date>

**Roles read:** <n> (<n> scored, <n> low-fit) · **With a requirements table:** <n> of <n>

## Gap map
| Tier | Skill | Evidence | Source |
| Critical | <skill> | named in <x> of <y> low-fit roles, critical in <z> | evaluations |
| Medium | [domain] <gap> | no count | my reading |

## What blocked your last <n> passes
| Requirement | Passes | Missing / partial | Close calls | Next |

## Already on your résumé
<skills named as gaps that the résumé shows>

## Since <previous date>
Closed: … · New: … · Still open: …

## Suggested order
<the top three to five, one line each on why in this place>

## Learning plan
Links checked on <date>; they age, so ask again for a current set.

### <Tier>: <skill>
Study direction: <…>
Effort: <only if stated>
- [<name>](<link>): <why> (free)
```

- **Compare with the last map** when there is one from an earlier day: closed (gone, or now on the résumé), new, still open. Compare the gaps and tiers only, not the resources, which are searched fresh each time. A map made by other rules isn't comparable: say so instead of announcing gaps closed.
- In the conversation: one line of totals, the top three gaps with their evidence, what closed since last time. Then: "If you've picked up any of these since, tell me and I'll add it to your résumé, with where you used it."

## One posting only

For "what am I missing for this job?": the `missing_skills` of its match, or its requirements against the résumé and saved answers, with the same name matching. Give two lists, missing and already shown. An empty list means "none found by this check", not "you cover everything".
