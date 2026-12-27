---
name: irb-ethics-application
description: Draft the human-subjects ethics (IRB/REC) application and a plain-language informed consent form for a research study, screen which review path is likely (exempt candidate, expedited, full board) against 45 CFR 46.104, and check a consent draft for the nine 46.116(b) basic elements, the key-information opener and reading grade level. Use when someone asks for an IRB protocol, ethics application, consent form, information sheet, waiver of consent, exemption check, or readability of a consent form. Not for de-identifying data (use deidentification-anonymization), data management plans (use data-management-sharing-plan), clinical trial registration or reporting checklists (use reporting-guidelines-checker), or non-US/EU law questions beyond pointing to the institution.
license: MIT
compatibility: Python 3.10+ standard library only. Regulation text re-checked on eCFR (network) when dates in references/facts.yaml have expired. Institution forms are supplied by the user.
metadata:
  version: '1.0'
  category: clinical-and-health
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: IRB, ethics, informed consent, 45 CFR 46, exempt research, readability, human subjects, waiver of consent
---

# IRB / ethics application and informed consent

Prepare the application text and consent form, and run two scripts that catch missing consent elements and an
unwieldy reading level. The skill drafts; the institution's IRB decides review level, exemption and approval.

## When to use / when not

- Use to draft protocol sections, a consent form or information sheet, a waiver/alteration justification.
- Use to screen the likely path (`scripts/screen_path.py`) and to check a consent draft (`scripts/consent_check.py`).
- Not for de-identification mechanics: use **deidentification-anonymization**.
- Not for the data sharing plan text: use **data-management-sharing-plan**.
- Not for reporting checklists: use **reporting-guidelines-checker**.
- Not for outside the US federal framework (UK HRA, EU CTR, national laws): state that only the 45 CFR 46
  Common Rule is covered and send the user to the institution's ethics office.

## Intake

| Input | Why | If missing |
|---|---|---|
| Institution and its IRB template/portal | Template overrides this skill | Ask; if none, use `references/review-paths.md` headings and say so |
| Study aims, design, procedures, duration per participant | Protocol and consent content | Stop and ask |
| Population (adults, minors, prisoners, patients, employees) and recruitment | Exemption and vulnerable-group rules | Ask; never assume adults only |
| Data: identifiable? sensitive? recorded? shared? | Exemption branch and confidentiality text | Ask |
| Funding source, FDA-regulated product? | 21 CFR 50/56 apply to FDA-regulated work | Ask; default "unknown" blocks exemption talk |
| Target reading grade from the institution | `--target-grade` for the checker | Use 8 and label it "default, not institutional" |

## Rules

1. NEVER state that a study "is exempt", "qualifies for expedited review" or "will be approved". Write
   "candidate exempt category 46.104(d)(2)(i), determination by <institution office> required".
2. NEVER invent contacts, phone numbers, IRB protocol numbers, compensation amounts, or institutional
   policy. Insert `[TO FILL: <what>]` and list each one in the report.
3. NEVER copy another study's text as if it fit; every risk and procedure must come from the user's inputs.
4. Do not state regulation text, element numbers, exemption categories or review thresholds from memory; read
   `references/facts.yaml`, and re-open the source URL when `expires` has passed. If a lookup fails, write
   `[UNVERIFIED: reason]` and keep going; never fill the gap.
5. Consent language is addressed to the participant ("you"), active voice, short sentences; no exculpatory
   language that waives rights.
6. Vulnerable groups (children, prisoners, cognitively impaired, employees/students of the PI) are escalated, not self-cleared.

## Verify first

| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| Basic consent elements | eCFR 45 CFR 46.116(b) | open URL, compare to checker's list | `cfr45.46.116.b.basic_elements` |
| Key-information opener | 46.116(a)(5)(i) | open URL | `cfr45.46.116.a5i.key_information` |
| Exempt categories and subpart limits | 46.104(b), (d) | open URL | `cfr45.46.104.d.exempt_categories`, `cfr45.46.104.b.subparts` |
| Waiver/alteration findings | 46.116(f)(3) | open URL | `cfr45.46.116.f.waiver` |
| FDA-regulated consent elements | 21 CFR 50.25 | open URL | `cfr21.50.25.fda` |

## Procedure

Do not stop until step 6 passes.

1. **Collect intake** (table above). Done when every row is answered or marked `[TO FILL]`.
2. **Screen the path.** Write `answers.txt` with the 14 yes/no keys listed in `python scripts/screen_path.py --help`
   (one `key=yes|no` per line), run `python scripts/screen_path.py answers.txt --json`. Read `references/review-paths.md`.
   Report the output verbatim as "screening aid". If `blockers` is non-empty, say exemption is not suggested.
3. **Draft the application** with the institution template headings (or review-paths.md headings). Each
   section cites the user input it came from. Risks: list real ones (privacy breach, distress from topic,
   coercion) with a minimisation measure each; do not write "no risk".
4. **Draft consent** in this order: key-information summary first (46.116(a)(5)(i)); then purpose and
   procedures with time; risks; benefits (say if none to the participant); alternatives (including not
   taking part); confidentiality and data sharing (the b(9) statement, choose one of the two options and
   say which); compensation and injury (compensation statement is required text if more than minimal risk); contacts; voluntary participation
   and right to stop. Save as `consent.md`.
5. **Check the consent.** Run `python scripts/consent_check.py consent.md --target-grade <G> --json`.
   Expect `coverage` all true and `readability.fk_grade` <= target. Fix: shorten flagged `long_sentences`, swap
   jargon, add missing element. A keyword hit is not adequacy; read each element yourself.
6. **Waiver/alteration (only if requested).** Read 46.116(f)(3) via facts, address each finding in
   writing from the user's facts; do not assert a finding you cannot support (for example "could not
   practicably be carried out").

## Verification gate

```bash
python scripts/consent_check.py consent.md --target-grade <G>
```

Exit 0 required (or exit 1 with every remaining gap listed under Not checked, only if the user accepts it).
At most two fix-and-rerun loops, then report what still fails.

## Output contract

```markdown
## IRB package
- Institution/template: <name | none supplied>  Review path: candidate <category | expedited/full> (status: unverified, IRB decides)
- Screening output: <screen_path.py JSON>  Blockers: <list | none>
- Consent check: FK grade <n> vs target <G> (source: consent_check.py); missing elements: <list | none>   (status: verified)
- Regulation text used: <facts.yaml keys, verified date>
- Placeholders to fill: <each [TO FILL]>
- Files: application.md, consent.md
- Not checked: <institution policy, local law, adequacy of risk analysis, translation, assent forms for minors, HIPAA authorization, FDA 21 CFR 50/56>
```

## Stop and escalate

| Situation | Action |
|---|---|
| Participants are children, prisoners, or adults lacking capacity | Draft nothing final; flag subpart D/C and send to the HRPP office |
| User asks to start data collection before approval or to call the study exempt themselves | Decline; the institution decides |
| Deception, covert recording, or sensitive illegal-behaviour data | Flag; waiver/alteration needs documented IRB findings, no assurances of confidentiality you cannot keep |
| FDA-regulated drug, device or biologic | Stop; 21 CFR 50/56 apply, not only 45 CFR 46 |
| Study outside the US or with EU participants | State GDPR/local ethics law is out of scope; point to the ethics office and DPO |

## Worked example

Input: online anonymous survey on study habits, adults, no identifiers, no deception. Answers: interviews_surveys_or_tests=yes,
identifiable=no, others no. `screen_path.py` prints candidate `46.104(d)(2)(i)`. Report: "candidate exempt
category 46.104(d)(2)(i); the university IRB office must determine." Consent check: grade 7.9, all nine
elements present, status verified.

Unverified case: "Does our HRPP let me self-certify exemption?" Output: "Not determinable: depends on
the institution's policy, which I have not been given. [UNVERIFIED]. Ask the HRPP office."

## Known traps

- The checker's syllable count is a heuristic; grades differ by about +/-1 from Word or other tools (2026-12-22).
- Keyword presence for "contacts" and "compensation" can be satisfied by unrelated words; always read those lines (2026-12-22).
- Broad consent has its own required elements at 46.116(d) and no key-information opener; this skill does not draft it (2026-12-22).
- Many institutions require their own template wording; their template wins over this skill (2026-12-22).

## Related skills

| Skill | Switch when |
|---|---|
| deidentification-anonymization | You need the redaction/k-anonymity work described in the confidentiality section |
| data-management-sharing-plan | Funder DMSP needed |
| reporting-guidelines-checker | Manuscript checklist |
| qualitative-coding | Consent covers quoting interview data and you are coding it |
