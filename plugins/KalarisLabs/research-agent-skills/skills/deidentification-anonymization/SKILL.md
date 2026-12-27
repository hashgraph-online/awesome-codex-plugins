---
name: deidentification-anonymization
description: De-identify research data before sharing or analysis - redact direct identifiers from free text (interview transcripts, clinical notes, open survey answers) with a reviewable redaction log, check tabular data for k-anonymity and l-diversity, and map the result to HIPAA Safe Harbor (45 CFR 164.514(b)(2)), Expert Determination and GDPR pseudonymisation vs anonymisation. Uses Presidio when installed and a standard-library regex fallback. Use when someone asks to anonymise transcripts, remove PII or PHI, de-identify a dataset for a repository or IRB, check the 18 Safe Harbor identifiers, assess re-identification or linkage risk (for example a voter roll join), or check whether a patient CSV with quasi-identifiers such as age, sex and zip is safe to share at a required k. Not for DICOM pixel/header de-identification (pointer only), consent forms (use irb-ethics-application) or transcription itself (use interview-transcription-diarization).
license: MIT
compatibility: Python 3.10+ standard library for both scripts. Optional presidio-analyzer (requires Python 3.11-3.14) plus a spaCy English model for NER. Runs offline; no data leaves the machine.
metadata:
  version: '1.0'
  category: clinical-and-health
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-18'
  review-interval-days: '90'
  status: active
  tags: de-identification, anonymisation, PII, PHI, HIPAA Safe Harbor, GDPR, pseudonymisation, k-anonymity, l-diversity, Presidio, redaction
---

# De-identification and anonymisation

Remove or reduce identifiers in research data, record every change in a log a human can review, and state
the residual risk honestly. Scripts do the detection and the arithmetic; a person signs off.

## When to use / when not

- Use for free-text redaction of transcripts, notes, open-ended survey answers, chat logs (`redact_text.py`).
- Use for re-identification risk on tables: k-anonymity, l-diversity, unique records (`kanon_check.py`).
- Use to decide which legal frame applies (HIPAA Safe Harbor, Expert Determination, GDPR) and to word the
  data-sharing statement.
- Not for writing consent forms or IRB protocols: use **irb-ethics-application**.
- Not for producing the transcript: use **interview-transcription-diarization**, then come back here.
- Not for DICOM images: read `references/dicom.md` for the pointer and stop; this skill has no DICOM tooling.

## Intake

| Input | Why | If missing |
|---|---|---|
| Data files and type (text / table / images) | Picks the script | Stop and ask |
| Jurisdiction and regime (US HIPAA covered entity? EU/UK GDPR? both? neither) | Decides the standard to meet | Ask; never assume HIPAA applies |
| Intended release (internal analysis, controlled access, open repository) | Sets how much residual risk is acceptable | Ask; default to treating it as open release |
| Participant/staff roster and site names | Regex cannot find unlisted names | Ask; if refused, require Presidio and full manual read |
| Quasi-identifiers and the k / l thresholds | `kanon_check.py` needs them; thresholds are a policy choice | Ask the user or their data-sharing agreement. Never invent a k |
| Who reviews the redaction log | Automated redaction is a first pass | Ask; output stays "draft" until named |

## Rules

1. NEVER call the output "anonymous", "anonymised" or "fully de-identified". Write "de-identified under
   <method>, residual risk: <stated>". Anonymity under GDPR is a legal conclusion about all means
   reasonably likely to be used (Recital 26); a script cannot reach it.
2. NEVER send raw data to an online service or a hosted LLM to find identifiers. Run the scripts locally.
3. Redacted output and the redaction log go in a different folder from the originals. The `--key` file
   maps tags back to originals: it is identifiable data; store it like the raw data or do not create it.
4. Pseudonymised data (consistent tags, a key exists anywhere) is still personal data under GDPR Art. 4(5)
   and Recital 26. Say so.
5. Do not state legal text, identifier lists, thresholds or package versions from memory; take them from
   `references/facts.yaml` and re-check the source URL there. If a lookup fails, write
   `[UNVERIFIED: reason]` and keep going; never fill the gap.
6. Do not decide Expert Determination yourself. It requires a qualified expert's documented analysis
   (164.514(b)(1)); you can prepare the risk tables for that expert.
7. Every redaction decision a human overrides is recorded in the log's `review` column.

## Verify first

| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| Safe Harbor identifier list and ZIP/age rules | eCFR 45 CFR 164.514(b) | open URL in facts | `hipaa.safe_harbor.identifiers` |
| Expert Determination wording | eCFR 45 CFR 164.514(b)(1) | open URL | `hipaa.expert_determination` |
| Pseudonymisation definition | GDPR Art. 4(5) | open URL | `gdpr.art4_5_pseudonymisation` |
| Anonymous information scope | GDPR Recital 26 | open URL | `gdpr.recital26` |
| EDPB pseudonymisation guidance status | EDPB site | check if a final version replaced the consultation draft | `edpb.guidelines_01_2025` |
| Presidio version / Python range | PyPI | `pip index versions presidio-analyzer` | `presidio.version` |

## Procedure

Do not stop until step 7 passes.

1. **Classify the data and regime.** Fill the intake table. Read `references/legal-frames.md` and pick
   one row of its decision table (Safe Harbor / Expert Determination / GDPR pseudonymisation / GDPR
   anonymisation claim / none). Done when the chosen frame and release level are written down.
2. **Prepare lists.** Write `roster.txt` (one name per line: participants, interviewers, family members
   mentioned, clinicians) and `terms.txt` (clinics, employers, schools, small towns, unique job titles).
3. **Redact free text.** Run
   `python scripts/redact_text.py data/*.txt --names roster.txt --split-names --terms terms.txt --keep-year --out-dir redacted --log redaction_log.csv --check-residual --json`.
   Expect a JSON summary with `engine`, `redactions`, `by_entity`, `residual_hits`, `warnings`.
   If `engine` is `regex`, the warning says names and places outside your lists are NOT detected:
   either install Presidio (`pip install presidio-analyzer` then `python -m spacy download en_core_web_lg`)
   and rerun with `--engine presidio`, or require a full manual read in step 5.
   Drop `--keep-year` if the frame is Safe Harbor and the date is linked to someone aged over 89.
4. **Tables: check k and l.** Choose quasi-identifiers with `references/quasi-identifiers.md`. Run
   `python scripts/kanon_check.py data.csv --qi age_band,sex,zip3 --sensitive diagnosis --k <K> --l <L> --json`.
   Exit 1 lists failing classes. Generalise (wider bands, ZIP3, year only) or suppress the listed records,
   then rerun. Report the final `min_class_size`, `unique_records`, `max_prosecutor_risk`.
5. **Human review.** The reviewer opens `redaction_log.csv`, checks every row (`review` = ok / false-positive
   / restored), and reads every redacted file end to end for indirect identifiers the script cannot see:
   rare diagnoses, job + employer, family events, quoted local news. Record extra manual redactions.
6. **Residual-risk statement.** Write it with the template in Output contract.
7. **Gate.** Run the verification gate. Done when both commands exit 0 and the reviewer is named.

## Verification gate

```bash
python scripts/redact_text.py data/*.txt --names roster.txt --terms terms.txt --out-dir redacted --log redaction_log.csv --check-residual
python scripts/kanon_check.py release.csv --qi <QIs> --k <K>   # only for tabular releases
```

Both must exit 0. At most two fix-and-rerun loops; then report what still fails with the log rows.

## Output contract

```markdown
## De-identification report
- Data: <files, n records / n transcripts>   Regime: <HIPAA Safe Harbor | Expert Determination (pending expert) | GDPR pseudonymised | none>
- Engine: <presidio x.y.z | regex only>  (source: redact_text.py --json)
- Redactions: <n by entity>  Residual regex hits after redaction: <0 | list>   (status: verified)
- k-anonymity: QIs <...>; min class <n>; unique records <n>; k required <K> from <policy source>   (status: verified | not-applicable)
- Manual review: <name/role>, <date>, <n rows overridden>   (status: verified | missing)
- Safe Harbor coverage: table of 18 identifiers -> handled by (script/manual/not present) (references/legal-frames.md)
- Residual risk: <specific remaining risks, e.g. rare occupation in P07; dates shifted not removed>
- Legal status: "de-identified under <method>"; NOT "anonymous". Key file: <none | location, access>
- Not checked: <e.g. audio files, images, metadata in .docx, free-text fields in the CSV>
```

## Stop and escalate

| Situation | Action |
|---|---|
| Data are DICOM, photos, video or voice audio | Stop. Voice prints and full-face images are Safe Harbor identifiers; point to `references/dicom.md` and the user's privacy office |
| User wants the data called "anonymous" for an open repository under GDPR | Explain Rule 1 and Recital 26; escalate to the DPO / data steward |
| `kanon_check.py` cannot reach the required k without destroying the analysis | Stop; options are controlled access or Expert Determination, decided by the data owner |
| Data include a rare disease cohort, small community, or a named organisation | Flag high residual risk; require the reviewer to read every record |
| Request is to re-identify people or link datasets to find individuals | Refuse |

## Worked example

Input: 12 interview transcripts, EU university, release to a controlled-access repository; roster given.
Run step 3 with `--engine regex` (no Presidio). Output: `redactions: 214, by_entity: PERSON 120, DATE 41,
PHONE 3 ...`, `residual_hits: []`, warning about unlisted names. Report: "Pseudonymised (GDPR Art. 4(5));
consistent tags; key file not created; reviewer J. Doe read all 12 files and added 9 manual redactions
(two employer names, one village). Residual risk: participants' job roles plus the named sector may
identify P03 and P11 to colleagues. Not anonymous."

Cannot-do case: "Make this MRI dataset anonymous for OpenNeuro." Output: "Not handled here: DICOM headers
and face features in structural scans need DICOM confidentiality profile tooling and defacing; see
references/dicom.md. Status: not-applicable for this skill."

## Known traps

- PowerShell `Set-Content -Encoding utf8` adds a BOM; scripts read `utf-8-sig`, but other tools may not
  (observed 2026-12-18).
- The regex PHONE pattern also matches some numeric ranges such as "2019-2020 1234"; the log shows them for
  review (2026-12-18).
- 5-digit ZIP codes are only caught after a US state abbreviation or the word "zip/postcode"; a bare 5-digit
  number is left for the reviewer (2026-12-18).
- Presidio's DATE_TIME and LOCATION have false positives on words like "May" and "Will"; keep the score
  threshold and review the log (2026-12-18).
- Tags like `[PERSON_3]` are consistent across files in one run only; running files in separate batches
  restarts numbering.

## Related skills

| Skill | Switch when |
|---|---|
| interview-transcription-diarization | You still need the transcript from audio |
| qualitative-coding | Redacted transcripts are ready for coding |
| irb-ethics-application | You need the consent wording about data sharing and de-identification |
| data-management-sharing-plan | You are writing the DMSP that describes this process |
