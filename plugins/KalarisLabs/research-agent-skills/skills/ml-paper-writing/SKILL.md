---
name: ml-paper-writing
description: Help authors plan, draft and check machine-learning papers for NeurIPS, ICML, ICLR, ACL/ARR and AAAI. Every section is built from the authors' own results and verified citations, with venue limits read from references/facts.yaml and checked against the current call. Use when the user says "NeurIPS paper", "ICML submission", "ICLR paper", "ACL ARR paper", "AAAI paper", "ML paper abstract", "paper checklist", "camera-ready for an ML conference", or "convert my paper to another venue". Not for systems venues; use systems-paper-writing instead. Not for HCI; use hci-paper-writing. Not for position-track opinion pieces; use perspective-and-commentary.
license: MIT
compatibility: Python 3.9+ standard library for the checks; LaTeX for templates. Venue rules were checked on 2026-12-22 and must be re-checked at each venue's current call. No paid service is required.
metadata:
  version: '2.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: ML papers, NeurIPS, ICML, ICLR, ACL, ARR, AAAI, LaTeX, checklist, citations, narrative
---

# ML paper writing

Papers are judged on one clear contribution, supported by rigorous evidence and honest
limitations. The agent drafts and checks. The authors decide the claims, supply every
result and approve each stage; the agent never presents a draft as final.

## When to use / when not

- Use for ML/AI conference papers: planning the narrative, drafting sections from the authors' results, checklists, venue conversion.
- Use `systems-paper-writing` for OSDI, SOSP, NSDI, ASPLOS, EuroSys.
- Use `hci-paper-writing` for CHI-style venues; `perspective-and-commentary` for position-track papers.
- Use `scientific-writing` for the evidence ledger and consistency checks; `citation-verification` for the bibliography.
- Use `rebuttal-and-response-to-reviewers` after reviews arrive; `reproducibility-statement` for artifact statements.

## Intake

| Input | Why | If missing |
|---|---|---|
| Venue, year, track | Limits, checklist and AI policy differ | Ask. Never assume last year's rules |
| Results: tables, logs, scripts, seeds | Numbers must come from them | Stop; ask. Write `[INPUT NEEDED: result]` in the draft, never a number |
| The contribution in one sentence, in the authors' words | Everything hangs on it | Ask; propose wording only for the authors' approval |
| Code/data availability and licences | Statements and checklist answers | `[INPUT NEEDED]` |
| AI tools used in research and writing | Disclosure is mandatory at several venues | Ask; do not write "none" |
| Existing `.bib` or source papers | Citations | Build from retrieved records only |

## Rules

- MUST get every number, table value and figure from the authors' files or scripts. Never estimate, round up or "fill in plausible" results, hyperparameters, seeds, compute or baselines.
- MUST get approval of the one-sentence contribution before drafting anything else, and show each drafted section for review; do not present the whole paper as finished.
- MUST disclose AI use per the venue's rule; some tracks require the paper to be mainly human-written. Ask the authors; do not decide for them.
- NEVER write a BibTeX entry from memory. Build entries from Crossref, arXiv or publisher records, then run the `citation-verification` skill's `verify_citations.py`.
- Do not state page limits, checklist contents, deadlines, template names or AI policies from memory; read `references/facts.yaml`, open the venue's call, and re-check. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Page limit and what is excluded | The venue's current author instructions | Open the URL in `source` | `neurips2026.main.pages`, `icml2027.pages`, `iclr2027.pages`, `arr.length_and_limitations`, `aaai27.pages` |
| Required checklist or statements | Same | Open | `neurips2026.main.checklist`, `icml2027.impact_statement`, `arr.responsible_nlp_checklist` |
| AI-use disclosure | Venue AI policy | Open; tracks differ | `icml2027.ai_disclosure`, `iclr2027.ai_statement` |
| Template for this year | Venue's style-file page | Download the current zip | `venue.template_year` |
| Deadlines | The call | Open; they are not stored here after they pass | `icml2027.dates` |
| Venue not listed (COLM, others) | Its call for papers | Open | none: `[UNVERIFIED]` |

## Procedure

1. **Fix the target.** Ask venue, year, track. For each fact in the Verify-first table whose `expires` has passed, open the source and compare. Write `limits.json` (`{"venue":..., "content_pages":..., "source":..., "checked":...}`). Done when each limit has a URL and date.
2. **Confirm the contribution.** Propose "one sentence" to the authors using the Narrative principle below; wait for approval.
3. **Collect results** into `results/` (tables, logs, scripts). Register each claim with the `scientific-writing` ledger or a plain `claims.csv` (claim, file, line). Done when every number planned for the paper has a source file.
4. **Draft in this order.** Read `references/writing-guide.md` (section-level advice) and `references/writing-philosophy.md` (sentence-level clarity) first; for a draft from a code repository read `references/from-research-repo.md`. Show each section for approval: Figure 1, abstract (five sentences: what you achieved; why hard and important; how, with specialist keywords; evidence; the most notable result), introduction (contribution list of 2-4 items), method (enough to re-implement), experiments (each states the claim it supports), related work (organised by approach, not paper by paper), limitations, impact or ethics statements the venue requires, and the AI disclosure.
5. **Citations.** Search with the `paper-lookup` skill; build the `.bib` from retrieved records; verify with `citation-verification`. Done when no entry is `mismatch` or `not-found`.
6. **Template.** Download this year's official style files from the venue. If you start from `templates/`, check the year in the folder name against `venue.template_year`; the bundled folders carry older years and are not current. Conversion between venues: `references/latex-templates-and-conversion.md`.
7. **Checklist.** Fill the venue's checklist from `claims.csv` and the draft; each "yes" names a section. See `references/checklists.md` (older-cycle summary: re-open the live checklist before use).
8. **Length check.** Compile the PDF, then run `python ../venue-templates/scripts/validate_format.py --file paper.pdf --max-pages <N> --source-url <call URL>` from the `venue-templates` skill. Exit 0 required; N comes from `limits.json`.
9. **Consistency.** Run the `scientific-writing` skill's `check_consistency.py` or compare numbers in abstract, text and tables by hand against `results/`.
10. **Report** per the Output contract.

## Verification gate

Step 5 has no unresolved citation, step 8 exits 0 with the limit from the current call, every number traces to `results/`, the AI disclosure matches what the authors said, and the authors approved the contribution sentence. Max 2 fix-and-rerun loops, then report what still fails.

## Output contract

```
Venue/year/track: <...> (rules from <URL>, checked <date>)
Contribution (approved by authors: yes/no): <sentence>
Files: paper.tex, paper.bib, limits.json, claims.csv, checklist answers
Gates: citations <n verified/n total>; length <exit code>; consistency <result>
Claims: | claim | source file | status verified/unverified/missing |
Disclosures: AI use <authors' text|missing>, funding <text|missing>, conflicts <text|missing>
Not checked: correctness of the science, baselines fairness, novelty, anonymization of supplementary files and links, ethics review
```

## Stop and escalate

| Situation | Action |
|---|---|
| Results are incomplete, inconsistent or contradict the claim | Stop drafting the affected sections; list the conflicts; do not smooth them over |
| Venue's call for this year is not published | Write `[UNVERIFIED: <year> call not published]`; do not reuse last year's limit as this year's |
| A track forbids substantial AI-written text | Tell the authors; restrict the agent to planning, checking and copy-editing the authors' own text |
| A citation cannot be verified | Mark `[UNVERIFIED]` in the text and the `.bib`; do not keep a plausible-looking entry |
| Supplementary code or links could reveal identity | Tell the authors to anonymize or remove them before submission |

## Worked example

User: "NeurIPS paper from this repo." Steps 1-2: open the current NeurIPS call, record 9 content pages; propose the sentence "Method X reduces Y by Z on benchmark B" with Z left as `[INPUT NEEDED]` until `results/` provides it. After approval, draft the abstract and ask about the AI-use disclosure. Step 8 on the compiled PDF exits 1 (10 content pages): cut the related-work section, rerun -> exit 0.

Case with no answer: "What is the COLM 2027 page limit?" Not in `facts.yaml`, call not opened -> `[UNVERIFIED: COLM 2027 call not checked]` and a request to open the call.

## Known traps

- Template zips are per year; reusing last year's style file can desk-reject (observed 2026-12-22; bundled folders are named 2025/2026).
- ICLR 2027's guidelines page gives both 9 and 10 pages for different phases; plan for 9 at submission (2026-12-22).
- NeurIPS tracks have separate calls and AI policies; the position track differs from the main track.
- Checklists inside the PDF are outside the page limit at NeurIPS but are separate forms at other venues.
- Do not cite error rates for AI-generated citations unless you open a source for the figure.

## Related skills

| Skill | Switch when |
|---|---|
| `systems-paper-writing` | OSDI, SOSP, NSDI, ASPLOS, EuroSys |
| `hci-paper-writing` | CHI, CSCW, UIST |
| `perspective-and-commentary` | Position track or opinion piece |
| `scientific-writing` | Ledger, consistency, declarations |
| `citation-verification` | Verify the bibliography |
| `rebuttal-and-response-to-reviewers` | After reviews |
