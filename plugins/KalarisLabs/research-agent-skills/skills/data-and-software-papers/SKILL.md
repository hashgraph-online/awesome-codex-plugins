---
name: data-and-software-papers
description: Write a data descriptor (Scientific Data style) or a software paper (JOSS style) so that every file name, checksum, version and claim of use comes from the repository or dataset, not from memory. Use when the user says "JOSS paper", "paper.md for my package", "data descriptor", "Scientific Data", "Data in Brief", "describe my dataset", "Data Records section", or "software paper for SoftwareX or JORS". Runs joss_check.py and inventory_from_repo.py. Not for research articles that use a dataset or tool; use scientific-writing instead. Not for the README or API docs; not for citation checking; use citation-verification instead.
license: MIT
compatibility: Python 3.9+ standard library. Offline. The venue rules were checked on 2026-12-22 and must be re-checked at the sources in references/facts.yaml.
metadata:
  version: '1.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: JOSS, data descriptor, Scientific Data, software paper, dataset, FAIR, paper.md, Zenodo, research software
---

# Data and software papers

A data or software paper describes an artifact. It does not report new findings. The
artifact must exist, be archived and be openly available before the paper is written.

## When to use / when not

- Use for a JOSS-style `paper.md` for research software, or a data descriptor for a deposited dataset.
- Use `scientific-writing` (original-research-article type) when the paper's main product is a finding.
- Use `reproducibility-statement` for a data/code availability statement in another paper.
- Use `citation-verification` for the `.bib` before submission; this skill only checks that keys resolve.
- Use `ml-paper-writing` for ML dataset or benchmark tracks; their rules differ.

## Intake

| Input | Why | If missing |
|---|---|---|
| Path to the repository or dataset folder | Files, licence and versions come from it | Stop and ask |
| Target venue (JOSS, Scientific Data, other) | Section list and limits differ | Default: ask. Do not guess a venue |
| Archive DOI (Zenodo, figshare, repository) and release tag | Papers must cite a fixed version | Mark `[UNVERIFIED: no archive DOI]`; tell the user to deposit first |
| Evidence of use: papers, users, integrations (software) | JOSS needs real research use | Write `[INPUT NEEDED: evidence of use]`; never infer use |
| Validation results or scripts (data) | Technical Validation is required | Ask. Do not invent checks |
| AI tools used for code, docs, paper, with versions | Disclosure is mandatory for JOSS | Ask; never assume "none" |

## Rules

- MUST get file names, sizes, formats and checksums from `scripts/inventory_from_repo.py`.
- MUST NOT report new research results. A data descriptor has no findings; a JOSS paper shows capability, not discoveries.
- MUST NOT state venue limits, section lists or policies from memory; read `references/facts.yaml` and re-check the source.
- MUST NOT claim research use, citations, downloads or stars that the user did not supply or that you did not read in a tool output.
- MUST NOT write the AI disclosure for the user. Fill it only from what the user states about their own AI use.
- Do not state versions, licences, DOIs or release dates from memory; get them from the repository files (`CITATION.cff`, `LICENSE`, git tags) or the archive record. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| JOSS word range and sections | https://joss.readthedocs.io/en/latest/paper.html | Open it; compare with `joss_check.py` defaults | `joss.word_range`, `joss.required_sections` |
| JOSS AI disclosure content | https://joss.readthedocs.io/en/latest/submitting.html | Open it | `joss.ai_disclosure_content` |
| JOSS eligibility (open source, research use) | same | Open it | `joss.repo_requirements`, `joss.research_use_evidence` |
| Data descriptor sections and limits | https://www.nature.com/sdata/submission-guidelines | Open it | `sdata.*` |
| Other journals (SoftwareX, JORS, Data in Brief, ESSD, GigaScience) | The journal's author guide | Open it; no rules for them are stored here | none: write `[UNVERIFIED]` |

## Procedure

1. **Route.** Software for research use: JOSS-style, read `references/software-paper.md`. A deposited dataset: read `references/data-descriptor.md`. Stop if the artifact has no public repository or archive.
2. **Check the facts.** Run `grep -n "expires" references/facts.yaml`. For each expired entry open its `source` and compare. Done when no expired entry is relied on.
3. **Inventory the artifact.** Run `python scripts/inventory_from_repo.py <dir> --csv inventory.csv --json`. Expect exit 0. Exit 1 lists hygiene problems (no LICENSE, empty files): report them; do not hide them.
4. **Collect inputs** from the intake table into `inputs.md`; mark gaps `[INPUT NEEDED: ...]`.
5. **Outline** from the reference file's section contracts. Show the outline; wait for approval if the user is present.
6. **Draft each section** only from inventory output, user inputs and sources you opened. Tag each claim with its source in a comment (`<!-- src: inventory.csv -->`).
7. **Citations.** Build `paper.bib` only from records you retrieved. Run the `citation-verification` skill's `verify_citations.py paper.bib`; do not stop until no entry is `mismatch` or `not-found`.
8. **Check.** JOSS: `python scripts/joss_check.py paper.md --bib paper.bib --json`. Data descriptor: read the Verification gate.
9. **Report** using the Output contract.

## Verification gate

- JOSS: `python scripts/joss_check.py paper.md --bib paper.bib --json` exits 0.
- Data descriptor: `python scripts/inventory_from_repo.py <dir> --json` exits 0, every file named in Data Records appears in `inventory.csv`, Background & Summary is at or under the limit in `facts.yaml` (count it with the `scientific-writing` skill's `section_budget.py`), and no section contains results or interpretation.
- At most 2 fix-and-rerun loops. Then report what still fails.

## Output contract

```
Artifact: <name, version, archive DOI [status]>
Venue: <venue> (rules checked <date> from <URL>)
Files: paper.md, paper.bib, inventory.csv
Gate: <command> -> exit <n>
Claims:
| claim | source | status (verified/unverified/missing/not-applicable) |
Not checked: <licence compatibility, reviewer-facing repository state, release tag exists, archive DOI resolves, scope fit>
```

## Stop and escalate

| Situation | Action |
|---|---|
| Software has no evidence of research use | Stop drafting the impact section. Tell the user JOSS requires real use; do not write aspirational text |
| No archive DOI or tagged release | Ask the user to deposit and tag first; mark `[UNVERIFIED]` |
| Dataset has human-subject or restricted data | Stop. Ask for consent, licence and access terms; do not describe controlled-access rules from memory |
| Data descriptor would need results to be convincing | Move the results to a research article; keep the descriptor technical |
| Paper is over the word limit after 2 trim passes | Move design detail into documentation; report remaining words |

## Worked example

Input: "Write a JOSS paper for `tidyspec` in ./tidyspec." Steps: inventory shows a LICENSE (MIT), tests/, no `CITATION.cff`; the user gives 2 papers that used it and says Claude Code wrote the unit tests. Draft sections cite only those 2 papers. AI disclosure uses the user's statement and asks them to confirm human review. `joss_check.py` exits 1: "too-short 612 words" -> expand State of the field with sources the user supplied, rerun, exit 0.

Case with no answer: "Say how many labs use it." No count is in the inputs -> write `[INPUT NEEDED: number of external users with evidence]` and say the paper cannot state a figure.

## Known traps

- JOSS guidance changed in early 2026: the paper now requires State of the field, Software design and Research impact statement, and an AI usage disclosure; older guides give 250-1,000 words (observed 2026-12-22).
- JOSS does not define how words are counted; the script excludes front matter, code blocks and References, so it is approximate.
- A Data Descriptor's Methods may be long, but Background & Summary is capped (700 words) and takes no subheadings.
- A software DOI from Zenodo resolves to the version record, not the concept record; cite the one the user means.

## Related skills

| Skill | Switch when |
|---|---|
| `scientific-writing` | The paper reports findings |
| `reproducibility-statement` | Only availability statements are needed |
| `citation-verification` | Bibliography needs verifying |
| `abstract-and-title` | Abstract or title polishing |
