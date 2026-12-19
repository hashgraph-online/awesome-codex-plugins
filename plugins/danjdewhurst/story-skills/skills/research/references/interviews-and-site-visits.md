# Interviews and Site Visits

People and places answer questions no book can: what a job smells like,
what a nurse says under her breath, how long the walk from the car park
really takes. Record them as research notes with `method: interview`,
`method: site-visit`, or `method: expert-review`.

```shell
story add research 'Night shift on a cardiac ward' --method interview \
  --accuracy must-be-accurate --risk medical --used-in chapter-07
```

## Preparing an interview

Use the research note’s `## Question`. Under `## Interview Plan` draft 8 to 12 open questions, broad to specific (“Walk me through a typical shift” to “What happens in the first five minutes?”). Ask about routines, senses, jargon and misconceptions. Avoid leading questions. Adapt the plot to the answers.

The author conducts the interview. Never contact anyone without explicit instructions. Exclude confidential patient, client and case details. Beforehand agree on notes or recording, storage, attribution (name, role or anonymous) and whether the interviewee wants passage review. Record terms under `## Consent`.

## Recording an interview

```markdown
## Interview Notes

- 2026-04-12, video call, 45 min. Recorded with consent; audio kept
  locally, not in the repo.
- Interviewee: charge nurse, 14 years cardiac (anonymous by request).
- > "You hear the arrest bell before you think. Your feet are already
  > moving." (00:12:40)
- Handover at 07:30 takes about 40 minutes; night staff rarely leave on
  time.
- Would not say what drugs are given first; follow up with a published
  protocol instead.
```

Give each quote a timestamp or page of notes. Mark paraphrase as
paraphrase. Keep private details (names, contact details, anything they
asked to keep out) out of the repository.

## Planning a site visit

Under `## Visit Plan` list distances, walking times, sightlines, sounds, smells, light by hour and season, signs, textures, access and changes since the story’s era. Check opening hours, entry and photography permissions first.

## Recording a site visit

Under `## Visit Notes` record the date, time, conditions and observations. Store photos outside the repository.

For `story continuity`, record each direct trip (including walks). Add a list entry to the origin location’s `routes` in frontmatter. Set `to` (destination location id), `hours` (positive number, minutes divided by 60) and optional `mode` (text). Routes are two-way. Add a return route at the destination only if it differs.

## Site visit example

```markdown
## Visit Notes

- 2026-05-03, 06:10-08:00, spring tide, overcast.
- Minsterworth bank to the church lych-gate: 7 minutes' walk.
- The bore is heard about 90 seconds before it is seen.
- Photos: 14, kept in the user's archive (not the repo).
```

## Expert review

An expert review is a reading of drafted passages, not an interview. Use
`method: expert-review` for the note, list the chapter ids read in
`used-in` (it takes chapter ids only, such as `chapter-07`; name the
specific passages under `## Findings`), record the reviewer in the
`reviewed-by` list, and log their corrections under `## Findings`. Triage the notes with the `feedback-triage` skill.
Notes with a `risk` need this review before the chapters are final.

After adding or updating interview, visit, or review notes, run
`story reindex .`, `story wordcount . --write`, and `story check .`.
