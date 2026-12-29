---
name: hci-paper-writing
description: Plan and check a human-computer interaction paper for CHI, CSCW, UIST or similar ACM venues. It fixes the contribution type, the length class, participant and ethics reporting, positionality for qualitative work and anonymization, then runs hci_check.py. Use when the user says "CHI paper", "CSCW", "UIST", "HCI paper", "user study paper", "ACM sigconf HCI", "contribution type", "positionality statement", or "anonymize my CHI submission". Not for ACM LaTeX template mechanics; use acm-sigconf instead. Not for ML or systems conference papers; use ml-paper-writing or systems-paper-writing instead.
license: MIT
compatibility: Python 3.9+ standard library. Offline. CHI rules change every year; the values in references/facts.yaml were checked for CHI 2027 on 2026-12-22 and must be re-checked against the current call.
metadata:
  version: '1.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: HCI, CHI, CSCW, UIST, user study, qualitative, positionality, anonymization, contribution type
---

# HCI paper writing

HCI papers are judged on the stated contribution, the rigor of the evidence for that type
of contribution, and clarity. Length should match the contribution. Participants,
ethics and positionality are reported, not implied.

## When to use / when not

- Use for CHI, CSCW, UIST, DIS and similar papers that report studies, systems, methods, theory or arguments about interaction.
- Use `acm-sigconf` for the ACM LaTeX template and accessibility fixes.
- Use `ml-paper-writing` or `systems-paper-writing` for those venues.
- Use `scientific-writing` for the evidence ledger, reporting-guideline selection and consistency checks that this skill assumes.
- Use `peer-review` or `rebuttal-and-response-to-reviewers` for the review phase.

## Intake

| Input | Why | If missing |
|---|---|---|
| Venue, year, track | Rules differ by year and track | Ask; never reuse last year's numbers |
| Contribution type (artifact, understanding users, system, method, theory, argument, replication) | Sets what reviewers look for | Ask the user to choose; do not choose for them |
| Study materials: protocol, N, recruitment, analysis, ethics approval | Must be reported accurately | `[INPUT NEEDED]` per item; stop on missing ethics |
| Data: transcripts, codes, measures, scripts | Numbers come from scripts or codes | Ask; never invent quotes or counts |
| Qualitative or quantitative | Different reporting | Ask |

## Rules

- MUST name the contribution type in the abstract or introduction and match claims to it.
- MUST NOT invent participant counts, demographics, quotes, scale scores, p-values or ethics approvals. Quotes come verbatim from the user's data with participant IDs.
- MUST keep anonymization: no author names, own-work phrasing like "our previous work", named repositories, grant numbers or lab identifiers in a review submission.
- Do not state venue length, abstract limit, template, deadline or policy from memory; read `references/facts.yaml` and open the current call. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.
- NEVER let AI-written text replace the authors' reflexive statements (positionality); ask the authors to supply them.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Length class and desk-reject threshold | The current CHI Papers call | Open it | `chi2027.length`, `chi2027.length_self_declaration` |
| Abstract limit | Same | Open it | `chi2027.abstract` |
| Template and anonymization | Same | Open it | `chi2027.template`, `chi2027.anonymization` |
| Contribution types and reviewer questions | The venue's "Contributions" page | Open it | `chi2027.contribution_types` |
| Concurrent submissions rule | Same call | Open it | `chi2027.concurrent_submissions` |
| Other venues (CSCW, UIST...) | Their own calls | Open them | none: `[UNVERIFIED]` |

## Procedure

1. **Check the facts.** Open each `source` in `references/facts.yaml` whose `expires` has passed. Done when you can state the length class, abstract limit and anonymization rule with the current call's URL.
2. **Fix the contribution type** with the user; read the matching questions from `references/contribution-types.md` and copy them into `outline.md` as the checklist the paper must answer.
3. **Select the reporting guideline.** Run the `scientific-writing` skill's `select_reporting_guidelines.py` for the study design (see its `references/reporting_guidelines.md`). For interview or focus-group work the candidates are SRQR and COREQ; confirm the choice with the user.
4. **Build the evidence ledger** for numbers and quotes with the `scientific-writing` scripts; every quote has a participant ID and a source file.
5. **Outline** per contribution type: Introduction with contribution list, Related Work, Method (participants, recruitment, procedure, ethics, analysis), Findings or Results, Discussion with design implications, Limitations. The user approves.
6. **Draft** from the ledger. Qualitative papers: authors supply the positionality statement.
7. **Check.** Run `python scripts/hci_check.py paper.md --json` (add `--qualitative` for interview studies; pass `--max-abstract`, `--short`, `--excessive` from the current call). Fix and rerun until exit 0 (max 2 loops, then report).
8. **Anonymize** for submission; run `hci_check.py` without `--camera-ready`; open the PDF's metadata and supplementary links by hand.
9. **Report** per the Output contract.

## Verification gate

`hci_check.py` exits 0 with thresholds from the current call; every quote and number traces to the ledger; ethics and consent statements exist and come from the user. Max 2 fix-and-rerun loops.

## Output contract

```
Venue/year/track: <...> (rules from <URL>, checked <date>)
Contribution type: <...>   Length class: <short|typical|long> (<n> main words)
Gate: hci_check.py -> exit <n>, errors <n>, warnings <n>
Evidence: | claim | ledger id | status verified/unverified/missing |
Disclosures: ethics <text|missing>, positionality <authors' text|missing>, AI use <text|missing>
Not checked: template conformance, accessibility of figures, supplemental anonymization, whether the contribution is novel
```

## Stop and escalate

| Situation | Action |
|---|---|
| No ethics approval or exemption statement for a human-subjects study | Stop drafting Methods; ask the user for the approval or the institution's exemption decision |
| Paper exceeds the excessive-length threshold | Propose cuts; do not invent a justification |
| Quotes are paraphrased from memory of a session | Refuse to present them as quotes; ask for transcripts |
| Related concurrent submission exists | Tell the user the call requires disclosure; do not decide for them |
| Participants include minors or vulnerable groups | Ask for the protocol approval and consent language; do not generalize |

## Worked example

Input: "Check my CHI draft; interviews with 14 nurses." `hci_check.py --qualitative` -> exit 1: `no-positionality`, `anonymization: named GitHub URL`. Fix: ask the authors for a positionality paragraph; replace the URL with an anonymous placeholder repository; rerun -> exit 0. Length class "typical-or-long" at 7,400 words.

Case with no answer: "What's the CHI 2028 word limit?" The 2028 call is not verified -> write `[UNVERIFIED: CHI 2028 call not checked]`, state the last verified year's value as such, ask the user to open the call.

## Known traps

- Papers under 5,000 words are "short" but go through the same review; mis-declaring the class can be desk-rejected (CHI 2027 call, 2026-12-22).
- Counting excludes references, captions and appendices at CHI; other venues count differently.
- Anonymization covers supplements and linked repositories, not only the PDF.
- `hci_check.py` counts words approximately and finds identifying text by pattern; always do a manual pass.

## Related skills

| Skill | Switch when |
|---|---|
| `acm-sigconf` | Template and PDF accessibility |
| `scientific-writing` | Ledger, reporting guidelines, consistency |
| `peer-review` | Reviewing papers |
| `rebuttal-and-response-to-reviewers` | Revise-and-resubmit response |
