# Research Practice

`story add research 'Tidal bore timing' --used-in chapter-03 --accuracy must-be-accurate --method fact --confidence low`. Choose method fact, reading, site-visit, interview or expert-review. Repeat `--risk` per concern. Route responses to feedback-triage. Keep invented setting rules in worldbuilding.

## What needs checking

Check all details a knowledgeable reader could dispute. Prioritize those that affect the plot. Include chronology, occupations, equipment, injuries and recovery, local law, travel, weather, tides, daylight, period technology, money, food, clothes, names and speech. Check borrowed science and behaviour even in invented worlds.

## Forming questions

Under `## Question` list each specific question the prose raises. Keep era and location as supplied. Record missing constraints as questions.

## Search plan

Before research write `## Search Plan` with search terms, primary records, secondary works, possible interviewees and sites. Describe sources to seek without inventing citations. Log dead ends and next leads.

## Judging sources

Start with dated primary evidence (records, diaries, official data, manuals, witnesses), then expert interpretations. Treat encyclopaedias, forums and AI summaries as leads only. Preserve both accounts of any dispute until the author decides which the story follows.

## Recording findings

Under `## Findings` answer each question briefly. Cite author or institution, title, date and page, section or URL inline. Add each source to `sources`. Quote only essential exact words with page or URL. Leave unsupported answers open.

## Interviews, visits and expert reviews

- Before an interview or use of a supplied transcript, confirm consent to notes or recordings, storage and attribution. Stop if those terms are unclear. Ask whether the interviewee wants to review passages. Record their preference and the agreed terms under `## Consent`. A refusal to review does not prevent agreed use. Keep private details and recordings out of the repository. Give timestamps or page numbers for quotes. Label paraphrases.
- For expert reviews, set `method: expert-review`. List chapter ids in `used-in`, identify the passages and corrections under `## Findings` and record the approved reviewer in `reviewed-by` after review. Route feedback to feedback-triage.

## Confidence

Reassess separately from status. A single good secondary source can suffice for limited story use at medium confidence.

- `high` — authoritative primary or two independent agreeing secondary sources
- `medium` — one reputable secondary source
- `low` — recall, inference, weak or undated evidence

## Accuracy levels

- `must-be-accurate` — verify real facts before final
- `blended` — source real parts and document inventions
- `invented` — internal consistency only, no sources or open-research warning

## Risk and reviewers

Flag potential harm or liability with all applicable risks:

- `legal` — courts, laws, police powers
- `medical` — symptoms, treatment, survival
- `weapons` — manufacture or operation
- `safety` — hazards readers could imitate
- `cultural` — culture, faith, community, identity
- `defamation` — identifiable people or organisations
- `technical` — engineering, aviation, security or other specialist systems

Give no professional advice or operational details that could cause harm. Refer defamation and sensitivity to editorial-review. Require qualified human review before affected chapters become final. Only after review add names or roles manually (no CLI flag):

```yaml
reviewed-by:
  - "Dr A. Patel, A&E consultant"
```

After edits run `story reindex .`, `story wordcount . --write`, then `story check .`.

## Deliberate departures

Record each deliberate change and reason under `## Story Use` so later checks preserve it.
