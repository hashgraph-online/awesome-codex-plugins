---
name: qualitative-coding
description: Code qualitative data (interview and focus-group transcripts, open survey answers) with a written codebook, verify that every quoted excerpt really occurs verbatim in the named transcript and speaker, compute intercoder agreement (percent agreement, Cohen's kappa, Krippendorff's alpha), and archive via REFI-QDA. Use when someone asks to code transcripts, build a codebook, do a first-pass coding with an LLM, check quotes, compute kappa or alpha, or prepare findings for NVivo, MAXQDA or ATLAS.ti. Not for producing transcripts (use interview-transcription-diarization), removing identifiers (use deidentification-anonymization), or quantitative text mining and topic models.
license: MIT
compatibility: Python 3.10+ standard library only. Works offline on CSV and text files. LLM first-pass only on de-identified text and tools permitted by the ethics approval.
metadata:
  version: '1.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '180'
  status: active
  tags: qualitative, coding, codebook, thematic analysis, intercoder reliability, Cohen's kappa, Krippendorff's alpha, REFI-QDA, verbatim quotes
---

# Qualitative coding with verified quotes

Every quote in a qualitative finding must exist in the data. This skill makes quotes checkable by script, makes agreement a
computed number, and keeps interpretation with the analyst.

## When to use / when not

- Use to build a codebook, code transcripts, check quote integrity (`scripts/verify_quotes.py`), and compute agreement (`scripts/intercoder.py`).
- Use to decide whether an agreement statistic suits the approach (`references/approaches.md`).
- Not for audio to text: use **interview-transcription-diarization**. Not for redaction: use **deidentification-anonymization**.
- Not for reporting checklists (COREQ/SRQR): use **reporting-guidelines-checker**.
- Not for statistical text mining or topic modelling of large corpora.

## Intake

| Input | Why | If missing |
|---|---|---|
| De-identified transcripts (text, speaker-labelled) | Quotes are checked against them | Stop; run the transcription and de-identification skills first |
| Research question and approach (codebook-based, reflexive thematic, grounded theory) | Decides whether agreement stats apply | Ask; default: codebook-based, and say so |
| Codebook (code, definition, include/exclude, example) or permission to draft one | Consistent coding | Draft with the user from a pilot of 2-3 transcripts; analyst approves |
| Unit of analysis (turn, sentence, paragraph) | Agreement needs identical units | Ask; never mix units |
| Second coder available? Agreement threshold the study uses | `intercoder.py` | Ask; if none, no agreement claim |
| Whether an LLM may be used and which tool | Ethics and data protection | Ask; default no LLM |

## Rules

1. NEVER include a quote in a finding that `verify_quotes.py` has not verified. A corrected quote is copied from the transcript, never reworded.
2. NEVER let an LLM's output be the analysis: it proposes; the analyst assigns codes and writes themes. Disclose any LLM use (model, version, date, prompt).
3. NEVER compute agreement on different units or on non-blind coding, and never report a coefficient without its threshold source and the number of units.
4. Do not state agreement thresholds, standards or citations from memory; read `references/facts.yaml`. They are conventions: use the study's own.
   If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.
5. Participant text is sensitive: no names in codes, memos or outputs; use participant codes.
6. Do not claim "themes emerged"; say who developed them and how.

## Verify first

| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| Whether agreement statistics fit the approach | McDonald et al. 2019; approach notes | read `references/approaches.md` | `irr.mcdonald2019` |
| Alpha conventions | facts.yaml | check the study's stated threshold first | `irr.krippendorff.convention` |
| REFI-QDA scope and caveats | qdasoftware.org | open source URL | `refi-qda.scope`, `refi-qda.codebook.caveat` |

## Procedure

Do not stop until step 6 passes.

1. **Intake** (table). Choose the approach with `references/approaches.md`. Done when approach and unit are written down.
2. **Codebook.** Write `codebook.csv` with columns `code,definition,include,exclude,example`. Pilot on 2-3 transcripts, revise, freeze a version number.
3. **Code.** Analyst (or LLM first pass per `references/approaches.md`) produces `codings.csv` with `code,file,quote,speaker`. Quotes are copied from transcripts.
4. **Verify quotes.** `python scripts/verify_quotes.py codings.csv --transcripts transcripts/ --codebook codebook.csv --json`.
   Exit 1: fix each problem by copying the exact text (`closest` in the output); `quote_not_found` means delete the row. Repeat max twice.
5. **Agreement (if codebook-based and a second coder exists).** Second coder codes a blind sample of units. Build `codes.csv`
   (`unit,coder,code`) and run `python scripts/intercoder.py codes.csv --min-alpha <study threshold> --json`. Read `disagreements`, discuss, revise the
   codebook definitions, recode, rerun on a fresh sample if definitions changed.
6. **Findings.** For each theme list codes, counts, and 1-3 verified quotes with participant code and file. Done when step 4 exits 0.
7. **Archive (optional).** Read `references/refi-qda.md`; export REFI-QDA from the QDA tool, de-identified.

## Verification gate

```bash
python scripts/verify_quotes.py codings.csv --transcripts transcripts/ --codebook codebook.csv
python scripts/intercoder.py codes.csv --min-alpha <T>      # only if agreement is claimed
```

Both exit 0. At most two fix-and-rerun loops, then report what still fails.

## Output contract

```markdown
## Coding report
- Approach: <...>  Unit: <...>  Codebook version: <n>  Transcripts: <n files>
- Quotes: <verified>/<checked> (source: verify_quotes.py)   LLM use: <none | model/version/date/prompt id>
- Agreement: alpha <x> (units <n>, coders <n>, threshold <T> from <source>) kappa <x> (source: intercoder.py) | not-applicable (reason)
- Themes: <theme> - codes - n excerpts - verified quotes (participant code, file)
- Not checked: <interpretive validity, saturation, whether quotes support the codes, member checking>
```

## Stop and escalate

| Situation | Action |
|---|---|
| Transcripts still contain names or are not cleared for an LLM | Stop; redact first or code manually |
| Approach is reflexive thematic analysis and the user wants kappa | Explain approach conflict (`approaches.md`); do not compute unless the user's study design demands it |
| Quote fails verification and the analyst "remembers" what was said | Do not keep it; check the audio or drop it |
| Only one coder and the user wants a reliability claim | Report not-applicable; offer a blind second-coder sample |
| Alpha below the study threshold | Report it as is; revise the codebook with the coders; never drop disagreeing units to pass |

## Worked example

Input: 12 transcripts, codebook of 15 codes, LLM first pass proposed 180 rows. `verify_quotes.py`: 171/180 verified, 7
`quote_not_verbatim` (closest text printed), 2 `quote_not_found`. Analyst replaces 7 with exact text, deletes 2; rerun 178/178... exit 0.
Second coder coded 40 units: alpha 0.71, kappa 0.69, threshold 0.667 from the pre-agreed analysis plan; disagreements concentrate on codes `Support` vs `Coping`; definitions revised.

Cannot-do case: "Show that themes are saturated." Output: "Saturation cannot be computed from codes alone; it is a judgement against the stated
criterion. Status: not-applicable; report new-code counts per transcript instead."

## Known traps

- Multi-label coding in one cell breaks agreement; split into binary per-code columns (2026-12-22).
- Percent agreement looks high when one code dominates; read kappa/alpha and per-code figures (2026-12-22).
- Quotes with `...` must use `[...]` and each part must occur in order; verify_quotes.py checks the parts only (2026-12-22).
- Curly vs straight quotes and double spaces are normalised, but word changes are not (2026-12-22).

## Related skills

| Skill | Switch when |
|---|---|
| interview-transcription-diarization | You need the transcript |
| deidentification-anonymization | Transcripts must be redacted before coding or archiving |
| reporting-guidelines-checker | Writing up with COREQ or SRQR |
| irb-ethics-application | Consent covers quotation and data sharing |
