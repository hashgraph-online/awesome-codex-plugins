---
name: preregistration-osf
description: Prepare an OSF preregistration (hypotheses, sampling and stopping rule, exclusions, variables, analysis plan), fetch an existing OSF registration read-only through the OSF API, and compare the registered plan against the final manuscript to list every deviation and check the registration preceded data collection. Use when someone asks to preregister a study, pick an OSF template, write a registered report Stage 1 plan, find or read a registration (osf.io id), or report deviations from a preregistration. Not for clinical trial registries (use clinical-trial-registration), power calculations (use statistical-power), or the study design itself (use experimental-design).
license: MIT
compatibility: Python 3.10+ standard library. osf_fetch.py needs network access to api.osf.io (read-only GET, no token); prereg_diff.py is offline.
metadata:
  version: '1.0'
  category: ideation-and-design
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: preregistration, OSF, registered report, deviations, open science, confirmatory, secondary data
---

# Preregistration on OSF

Write a plan precise enough to be falsifiable, register it before the data exist, and later show exactly what
changed. A script lists deviations; the author explains each one.

## When to use / when not

- Use to draft the plan text, choose an OSF template, or read someone's registration by its OSF id.
- Use at paper time to compare the registered plan with the manuscript (`scripts/prereg_diff.py`).
- Not for clinical trials: use **clinical-trial-registration** (ClinicalTrials.gov and WHO registries).
- Not for sample size maths: use **statistical-power**. Not for design choices: use **experimental-design**.
- Not for writing the manuscript: use **scientific-writing** after the deviation report.

## Intake

| Input | Why | If missing |
|---|---|---|
| Study type and data status (not collected / secondary / already seen) | Picks the template and the foreknowledge statement | Ask; never assume "not yet collected" |
| Hypotheses with predicted directions | Confirmatory claims | Ask; if none, register as exploratory and say so |
| Planned N, stopping rule, power basis | Sampling section | Ask; do not invent a power analysis |
| Measures, exclusions, analysis model, alpha, multiplicity | Analysis plan | Ask; list as `[TO FILL]` |
| Date data collection starts / started | Timeline check | Ask; required for the gate |
| OSF id of an existing registration (5 characters) | Fetching | Ask |

## Rules

1. NEVER write or imply a registration was submitted. This skill drafts; the author submits on osf.io.
2. NEVER backdate, and NEVER describe a registration made after observing data as a preregistration of those data.
3. NEVER invent hypotheses, sample sizes, exclusion rules or alpha levels; every item comes from the user.
4. Do not state OSF template names, embargo limits or API behaviour from memory; read `references/facts.yaml`
   and re-check the source when `expires` has passed. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.
5. Report every deviation, including harmless ones, and every unregistered analysis as exploratory.
6. Registrations cannot be edited after submission; changes go in an update with a reason.

## Verify first

| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| Current template names | OSF API | `curl https://api.osf.io/v2/schemas/registrations/` | `osf.schemas.current` |
| Embargo maximum | OSF help | open URL in facts | `osf.embargo.max` |
| Update not edit | OSF help | open URL in facts | `osf.registration.immutable` |
| Foreknowledge wording | OSF Preregistration schema | open URL in facts | `osf.template.foreknowledge` |

## Procedure

Do not stop until step 6 passes.

1. **Intake.** Fill the table. Done when each row is answered or marked `[TO FILL]`.
2. **Pick the template** with `references/templates.md`. Confirm the name still exists with the API call above.
3. **Draft the plan** section by section using the quality-bar table in `references/templates.md`. Save as
   `prereg_draft.md` with `## Heading` per template page/question. Every number comes from the user.
4. **Handoff.** The author pastes the text into a draft registration on osf.io and submits it. Record the
   registration id and `date_registered` afterwards. Done when the author supplies the id.
5. **Fetch** (when an id exists): `python scripts/osf_fetch.py <id> --out registered.json`. Expect JSON with `date_registered`,
   `schema`, `fields`. Exit 2 with HTTP 401/403 means private or embargoed: ask the author for the text.
6. **Diff at paper time.** Put the manuscript methods and analysis headings into `final.md` (one `## Heading` per
   topic matching the plan fields) and run
   `python scripts/prereg_diff.py registered.json final.md --data-start YYYY-MM-DD --json`.
   Exit 1 means deviations were found: write each row (changed, only_registered, only_final) into the
   deviation table with a reason from the author. A timeline VIOLATION is reported, not hidden.

## Verification gate

```bash
python scripts/prereg_diff.py registered.json final.md --data-start <date> --json
```

Exit 0, or exit 1 with every non-`unchanged` row appearing in the deviation table with a reason. Max two fix loops.

## Output contract

```markdown
## Preregistration report
- Registration: <osf id, schema, date_registered> (source: osf_fetch.py)  Data start: <date> (source: author)  Timeline: <ok | VIOLATION | unknown>
- Foreknowledge statement: <wording> (status: verified from author)
| Field | Status (unchanged/changed/only_registered/only_final) | Deviation and reason | Evidence |
- Confirmatory analyses: <list>  Exploratory (unregistered): <list>
- Not checked: <manuscript numbers vs analysis code, whether the plan was specific enough, template version drift>
```

## Stop and escalate

| Situation | Action |
|---|---|
| Data were already collected or seen | Use the Secondary Data template, state foreknowledge exactly; never call it a pre-data preregistration |
| Registration date is after data start | Report VIOLATION; the study is not preregistered as to that data |
| Clinical trial or intervention on patients | Stop; use **clinical-trial-registration** |
| Registration is private, embargoed or withdrawn | Do not guess its contents; ask the author for the PDF/text |
| Journal Stage 1 registered report | Follow the journal's own rules; this skill covers only the OSF part |

## Worked example

Registered: "N = 200, alpha .05, exclude failed attention checks". Final: "N = 187, alpha .05, exclude failed
attention checks and RT under 200 ms". `prereg_diff.py` returns changed rows for N (numbers `200` vs `187`) and
exclusions, exit 1. Report: both are deviations needing reasons; the RT rule was unregistered so the
analysis with it is exploratory.

Unfetchable case: "Read OSF registration 12345." returns HTTP 404/403. Output: "Cannot read: not public or wrong id.
Status: unverified; paste the text."

## Known traps

- Answer keys like `344-2` differ per template version; always map via the schema labels (osf_fetch.py does) (2026-12-22).
- Template names include near-duplicates and an "Outdated EGAP Registration (DO NOT USE)"; pick from the live list (2026-12-22).
- `prereg_diff.py` similarity is lexical; a one-word flip ("not") can score high, so read each changed row (2026-12-22).
- File answers (uploads) come back as file names only, not content (2026-12-22).

## Related skills

| Skill | Switch when |
|---|---|
| statistical-power | You need the N justification |
| experimental-design | The design is not settled |
| clinical-trial-registration | Human trial |
| irb-ethics-application | Ethics approval needed before data collection |
