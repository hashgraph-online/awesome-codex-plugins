---
name: interview-transcription-diarization
description: Transcribe interview or focus-group audio locally with WhisperX (faster-whisper plus pyannote speaker diarization), then quality-check the JSON transcript (unlabelled segments, wrong speaker count, repetition loops, low-confidence words, gaps) and produce a speaker-labelled text transcript ready for redaction and coding. Use when someone asks to transcribe interviews, label who is speaking, run WhisperX or pyannote, fix speaker labels, or check a transcript before analysis. Not for removing names and identifiers (use deidentification-anonymization), coding themes (use qualitative-coding), or live captioning and meeting-bot services.
license: MIT
compatibility: Python 3.10-3.13 for whisperx (see facts.yaml), ffmpeg on PATH, a Hugging Face read token plus accepted pyannote model conditions for diarization. transcript_qc.py needs only the standard library. Audio never leaves the machine.
metadata:
  version: '1.0'
  category: multimodal-and-emerging
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: transcription, diarization, WhisperX, pyannote, faster-whisper, interviews, focus groups, qualitative, speaker labels
---

# Interview transcription and diarization

Produce a transcript with speaker turns from audio, locally, and prove it is usable before anyone codes it.
Voice recordings are personal data; they stay on the researcher's machine.

## When to use / when not

- Use to transcribe interviews/focus groups with speaker labels (`scripts/transcribe.py`).
- Use to check a WhisperX JSON and render a labelled transcript (`scripts/transcript_qc.py`).
- Not for removing names/places from the transcript: use **deidentification-anonymization** next.
- Not for coding or themes: use **qualitative-coding**. Not for consent wording: use **irb-ethics-application**.
- Not for cloud transcription services or meeting bots; this skill refuses to upload audio unless the user shows the ethics approval permits it.

## Intake

| Input | Why | If missing |
|---|---|---|
| Audio files and the language(s) spoken | `--language`; wrong detection ruins output | Ask; never rely on auto-detect for short clips |
| Number of speakers per file | `--min-speakers/--max-speakers`, QC check | Ask; interview default 2, focus group needs a number |
| Recording length (seconds) | Coverage check | Run `ffprobe` or ask |
| Consent/ethics permission for local processing and storage period | Audio is identifiable | Ask; if unknown, stop and send to **irb-ethics-application** |
| Hugging Face token and accepted model conditions | Diarization weights are gated | Explain `references/setup.md`; offer ASR-only otherwise |
| Role mapping (interviewer / participant IDs) | Replace raw labels | Ask; use codes (P01), never real names |

## Rules

1. NEVER send audio or transcripts to an online service or hosted LLM. Run locally.
2. NEVER treat `SPEAKER_00` labels as identities. A human must listen to a sample from each speaker to assign roles.
3. NEVER put the Hugging Face token in files, command history shared with others, or chat output; use `HF_TOKEN` in the environment.
4. Do not state model names, versions, licences or gating rules from memory; read `references/facts.yaml` and re-check the source.
   If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.
5. Do not "clean up" what participants said: no paraphrasing, no filling inaudible parts. Mark `[inaudible hh:mm:ss]`.
6. Report accuracy as unmeasured unless a human checked a sample against audio; never quote a WER figure without measuring it.

## Verify first

| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| WhisperX version, licence, Python range | PyPI | `pip index versions whisperx` or the JSON URL | `whisperx.pypi` |
| Diarization prerequisites | WhisperX README | open URL | `whisperx.diarization.requirements` |
| Model licences and gating | Hugging Face model pages | open URL | `pyannote.models.licence`, `whisper.large-v3.licence` |
| pyannote.audio requirements | PyPI/GitHub | open URL | `pyannote.audio.pypi`, `pyannote.audio.quickstart` |

## Procedure

Do not stop until step 6 passes.

1. **Intake and consent check.** Fill the table. Done when ethics permission for local processing is confirmed or the user accepts the risk in writing.
2. **Environment.** Read `references/setup.md`. Check `ffmpeg -version` and `python -c "import whisperx"`. If missing, give the
   install hint; do not install system software yourself.
3. **Dry run.** `python scripts/transcribe.py a.wav --language en --diarize --min-speakers 2 --max-speakers 2 --dry-run`.
   Expect the whisperx command with the token masked.
4. **Transcribe one file first.** Run the same without `--dry-run`. Expect `transcripts/a.json`. Exit 2 means a prerequisite is missing; read the message.
5. **QC.** `python scripts/transcript_qc.py transcripts/a.json --expected-speakers 2 --duration <seconds> --json`. Fix by rerunning with other
   `--min/--max-speakers`, or a different model, or by manual correction. Loop at most twice per file.
6. **Label and render.** A human listens to ~30 s of each speaker and writes `roles.json`. Run
   `python scripts/transcript_qc.py transcripts/a.json --expected-speakers 2 --roles roles.json --txt transcripts/a.txt`.
   Done when exit 0. Then the whole batch; then hand to **deidentification-anonymization**.

## Verification gate

```bash
python scripts/transcript_qc.py transcripts/<file>.json --expected-speakers <N> --duration <sec>
```

Exit 0 for every file, plus a human spot-check of at least one 2-minute stretch per file against the audio (recorded in the report).

## Output contract

```markdown
## Transcription report
- Files: <n>  Tools: whisperx <ver> model <name> (source: facts.yaml / pip), diarization <model>
- Per file: speakers found vs expected, issues, warnings (source: transcript_qc.py)
- Human check: <who, file, stretch, errors found>   (status: verified | missing)
- Speaker roles: <mapping by code only>  confirmed by listening: <yes/no>
- Not checked: <overall WER, overlapping speech, dialect/accents, non-speech events, timestamp accuracy>
```

## Stop and escalate

| Situation | Action |
|---|---|
| User wants a cloud ASR or LLM to transcribe participant audio | Decline unless ethics approval explicitly permits; explain local option |
| Diarization finds a different speaker count than expected | Do not guess roles; rerun with bounds, listen, or label manually |
| Audio is a language WhisperX alignment does not support or heavy dialect | Report reduced reliability; require a full human read |
| Recording contains a minor, a crisis disclosure, or illegal activity | Stop; follow the protocol in the approved ethics application |
| Hugging Face terms not accepted / token missing | Cannot download gated model; give `references/setup.md` steps; offer ASR-only |

## Worked example

Input: `a.wav` (45 min, interviewer + participant), English. Steps 3-5 give: segments 612, speakers {SPEAKER_00: 301, SPEAKER_01: 311},
issues none, warnings: `low_confidence` 18%. A human listens, confirms 00 = interviewer, writes roles.json (`Interviewer`, `P01`),
re-runs with `--txt`. Report: speakers 2/2, one warning, human check of 12:00-14:00 found 3 word errors, WER not measured.

Cannot-do case: "Tell me the name of the second speaker." Output: "Diarization separates voices, it does not identify people. Status: not-applicable; use
the participant code from your recording log."

## Known traps

- Gated models: the download fails with an access error until the logged-in user accepts the conditions on the model page (2026-12-22).
- whisperx has an upper Python bound (<3.14 at verification); newer interpreters fail to install it (2026-12-22).
- By default the token stays in the `HF_TOKEN` environment variable and is not placed on the command line. Only `--token-in-argv` passes `--hf_token`, which shows up in process lists; on shared machines avoid it, use a personal account and a read-only token (2026-12-22).
- Diarization can split one person into two labels when audio level changes (2026-12-22).

## Related skills

| Skill | Switch when |
|---|---|
| deidentification-anonymization | Transcript text is ready to redact |
| qualitative-coding | Redacted transcript ready for coding |
| irb-ethics-application | Consent or ethics wording for recordings |
