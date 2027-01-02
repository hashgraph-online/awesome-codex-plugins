# ERC (European Research Council)

Read before step 3 when the target is an ERC grant (Starting, Consolidator, Advanced, Synergy, Proof of Concept).
Facts: `erc.*`. The Work Programme for the call year and the Information for Applicants override this file.

## Fetch
The Work Programme for the call year, "Information for Applicants", the proposal templates, and the evaluation rules
(https://erc.europa.eu). Save with dates. Save the call identifier (for example `ERC-2027-STG`) in `target.call_id`
only after reading it on the call page.

## Structure (WP 2026-2027, `erc.scientific_proposal.pages`)
| Part | Content | Limit |
|---|---|---|
| B1 | Extended synopsis (Scientific Proposal Part I) plus CV and Track Record | Part I 5 pages |
| B2 | Scientific Proposal Part II (full methodology) | 7 pages (StG/CoG/AdG), 10 pages Synergy |
Step 1 assesses Part I plus CV and track record; Part II and the interview matter only at step 2. Therefore Part I must
stand alone: do not leave the key idea for Part II. Budget justification sits outside the Part II limit (read the
template to confirm).

## Eligibility (`erc.eligibility.2027`)
From 2027, Starting Grant: from PhD defence to 10 years after; Consolidator: 5 to 15 years after; extensions
(parental leave, other documented breaks) change the window. Compute the window with the exact PhD date from the PI;
quote the call text for the extensions; never say "eligible" without both.

## Criteria
Excellence is the sole criterion (ground-breaking nature and methodology; PI). Copy the quoted wording from the call
into `requirements.yaml: criteria` as `ERC.EXC.RESEARCH`, `ERC.EXC.PI`.

## Contract notes
- Part I: the question, why it matters, the idea, the risk (high-risk/high-gain), the preliminary evidence. Use
  `types/project-description.md` contracts adapted to ERC's page budget.
- Do not duplicate Part I in Part II; Part II adds methods, work plan, feasibility.
- AI use: assist or draft per the call; ask the PI to check the call text for AI rules and put the quote in `ai_policy`.
