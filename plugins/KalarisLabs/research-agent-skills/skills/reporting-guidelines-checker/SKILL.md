---
name: reporting-guidelines-checker
description: Check a manuscript or protocol against the right reporting guideline (CONSORT 2025, SPIRIT 2025, STROBE, PRISMA 2020, ARRIVE 2.0, TRIPOD+AI, STARD 2015, CARE, COREQ, SRQR) by selecting the guideline, building an item-by-location table from the user's official checklist, and verifying every claimed location against the manuscript text. Use when someone asks which reporting guideline applies, to fill in or audit a CONSORT/PRISMA/STROBE/ARRIVE checklist, what is missing before journal submission, or for the version history of a guideline. Not for risk-of-bias tools (use systematic-review), trial registration (use clinical-trial-registration), or general manuscript editing (use scientific-writing).
license: MIT
compatibility: Python 3.10+ standard library only. Needs the official checklist text supplied by the user; no network access required. Versions re-checked online when facts.yaml entries expire.
metadata:
  version: '1.0'
  category: clinical-and-health
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: reporting guidelines, CONSORT, SPIRIT, STROBE, PRISMA, ARRIVE, TRIPOD, STARD, CARE, COREQ, SRQR, EQUATOR, checklist
---

# Reporting guidelines checker

Choose the correct reporting guideline version, then prove for each checklist item where the manuscript
reports it. A script rejects any claimed location whose quoted text is not in the manuscript.

## When to use / when not

- Use to select a guideline for a study type and confirm it is the current version.
- Use to complete or audit a checklist against a manuscript, protocol, or case report.
- Not for risk-of-bias judgement or review methods: use **systematic-review**.
- Not for registering a trial: use **clinical-trial-registration**; for OSF plans: **preregistration-osf**.
- Not for prose polishing: use **scientific-writing**.

## Intake

| Input | Why | If missing |
|---|---|---|
| Study design (RCT, cohort, SR, animal, prediction model, qualitative...) | Picks the guideline | Ask; do not guess from the title |
| Manuscript or protocol file (text/markdown) | Quotes are checked against it | Stop and ask |
| Official checklist text, with IDs at line starts | Item wording is copyrighted and version-specific | Ask the user to download it; never reconstruct items from memory |
| Target journal's required guideline/version | Journals may mandate one | Ask; default to the guideline in `references/guidelines.md` |

## Rules

1. NEVER reproduce or paraphrase-from-memory checklist item wording. Refer to items by ID and by the user's own text.
2. NEVER mark an item `reported` without a location and an exact quote from the manuscript.
3. NEVER fill a gap by writing text that "would satisfy" an item and calling it reported; if the manuscript lacks it, status is `not_reported` and the author must add real content.
4. Do not state guideline versions, item counts or citations from memory; take them from `references/facts.yaml`.
   If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.
5. A passing script means locations exist, not that items are adequately met. Say so.
6. Extensions (cluster trials, harms, abstracts) are separate checklists; ask which apply.

## Verify first

| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| Current version and citation of the guideline | publisher/EQUATOR | open source URL in facts | `consort2025`, `spirit2025`, `strobe`, `prisma2020`, `arrive2`, `tripod-ai`, `stard2015`, `care`, `coreq`, `srqr` |
| Top-level item count | facts.yaml | compare to `init` output | same key |
| Whether a newer update exists | EQUATOR Network search | search the guideline name | same key |

## Procedure

Do not stop until step 5 passes.

1. **Select the guideline** with the table in `references/guidelines.md`. Confirm the version is current via
   the facts key and a web check. State the choice and why. Done when one key (or an explicit "none fits") is named.
2. **Get the official checklist** from the user and save it as `official_checklist.txt`, items one per line
   starting with their ID. Run
   `python scripts/checklist_map.py init --guideline <key> --checklist official_checklist.txt --out mapping.csv`.
   Expect "wrote N item IDs (M top-level)". Exit 1 means the top-level count is not the verified count: wrong version or bad paste; fix before going on.
3. **Fill mapping.csv.** For every row set `status` (reported / not_applicable / not_reported), `location`
   (heading or line), and `quote` (short exact snippet; for not_applicable the reason). Read the manuscript
   itself; do not guess.
4. **Audit.** Run `python scripts/checklist_map.py check --guideline <key> mapping.csv --manuscript paper.md --json`.
   Expect `problems: []`. Fix each listed problem: wrong quote means correct the location or mark not_reported.
5. **Gap report.** For each `not_reported` item tell the author what real information is needed. Done when
   the gate passes and the report below is written.

## Verification gate

```bash
python scripts/checklist_map.py check --guideline <key> mapping.csv --manuscript paper.md
```

Exit 0 required. At most two fix-and-rerun loops; then report what still fails.

## Output contract

```markdown
## Reporting guideline check
- Guideline: <name, version, citation> (source: facts.yaml <key>, verified <date>)  Reason: <study design>
- Items: <N reported / N not_applicable / N not_reported> (source: checklist_map.py)
| Item ID | Status | Location | Evidence (quote) |
- Gaps for the author: <ID: what information is missing>
- Not checked: <adequacy of each reported item, extensions, journal-specific requirements, figures/flow diagram content>
```

## Stop and escalate

| Situation | Action |
|---|---|
| User wants checklist wording pasted or auto-filled from memory | Decline; ask for the official checklist file |
| `init` top-level count differs from the verified count | Stop; version mismatch, ask which checklist version the journal wants |
| Mapping quotes fail because the manuscript is a PDF scan or has no text layer | Stop; obtain a text version |
| Study fits no guideline (e.g. economics modelling) | Say none applies; do not force-fit |
| User asks to write missing content to pass the check | Provide questions to the author; do not invent methods or results |

## Worked example

Input: RCT manuscript `paper.md`, journal asks for CONSORT. Step 1 key `consort2025` (30-item checklist, BMJ
2025;389:e081123). `init` prints "wrote 36 item IDs (30 top-level)". After mapping, `check` exits 1 with
"item 8: quote not found in manuscript". Fix: the sentence was in a different wording; correct the quote.
Re-run exits 0; report 33 reported, 2 not_applicable, 1 not_reported (item on data sharing) with the author action.

Cannot-do case: "Fill in the STARD-AI checklist for me." Output: "STARD-AI final status is [UNVERIFIED]; use STARD
2015 unless the journal supplies the AI checklist. I need the official file."

## Known traps

- Older checklists remain widely hosted: CONSORT 2010 and SPIRIT 2013 pages still rank in search; confirm 2025 versions (2026-12-22).
- A citation seen as BMJ 2025;388 for CONSORT 2025 is wrong: Crossref gives volume 389 (2026-12-22).
- STROBE has three design-specific checklists with the same 22 top-level items (2026-12-22).
- Pasted checklists may use "Item 3" or table pipes; the ID extractor needs the ID at line start (2026-12-22).

## Related skills

| Skill | Switch when |
|---|---|
| systematic-review | You need review methods/risk of bias, not reporting |
| clinical-trial-registration | Trial registry entry |
| scientific-writing | Writing the missing sections |
| qualitative-coding | Producing the qualitative findings that COREQ/SRQR report |
