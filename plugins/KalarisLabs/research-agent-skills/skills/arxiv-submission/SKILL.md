---
name: arxiv-submission
description: Prepare a LaTeX paper's source for upload to arXiv and check it with a preflight script before the user submits, covering .bbl/.bib handling, figure formats, case-mismatched paths, private comments and files, hidden files, file size, license choice, endorsement, metadata, versions and replacements. Use when posting a preprint to arXiv, when arXiv's TeX processing fails, before uploading source, or when replacing a version after acceptance. Not for choosing a journal (use journal-selection), venue templates (use venue-templates), cleaning the .bib itself (use bibtex-hygiene), or double-blind venue anonymity rules (check the venue; use cover-letter-to-editor for the pitch).
license: MIT
compatibility: Python 3.9+ standard library for scripts/arxiv_preflight.py. A local TeX installation is needed only to build a .bbl. The skill never uploads anything; the user submits on the arXiv website.
metadata:
  version: '2.0'
  category: journal-formats
  maintainer: Kalaris Labs
  author: Kalaris Labs (Sayan Chowdhury)
  last-reviewed: '2026-12-18'
  review-interval-days: '90'
  status: active
  tags: arXiv, preprint, LaTeX, submission, open access, endorsement
---

# Posting to arXiv

arXiv source is public forever and its processing is automatic and unforgiving. The job is: clean the folder,
run the bundled preflight, fix what it finds, and give the user a short checklist of what only they can do
on arxiv.org. The only script is `scripts/arxiv_preflight.py` in this skill's folder; the user's project
does not contain it, so run it by its path in the skill folder and pass the user's project folder.

## When to use / when not

- Use when preparing or debugging an arXiv LaTeX upload, or planning a replacement (new version).
- Not for picking where to publish: use `journal-selection`. Not for templates: use `venue-templates`.
- Not for fixing the .bib content: use `bibtex-hygiene`. Not for verifying references: `citation-verification`.
- Not for double-blind venues' own rules about preprints: check that venue's policy first.

## Intake

| Input | Why | If missing |
|---|---|---|
| Path to the LaTeX project folder | The preflight reads it | Ask; if the user cannot share files, use the manual checklist in step 5 |
| Target venue's preprint/anonymity policy | Some venues restrict posting | Ask; if unknown, tell the user to check before posting |
| Compiler used (pdflatex, xelatex, latex+dvips) | Figure formats depend on it | Ask; default pdflatex |
| Intended license | Irrevocable once chosen | Ask; never choose for the user |

## Rules

- MUST run `scripts/arxiv_preflight.py` on the folder (or state it could not run) before declaring it ready.
- NEVER submit, upload, or claim you posted anything; arXiv submission is done by the user.
- NEVER invent arXiv rules, limits, category names or endorsement requirements. Use the "Verify first" table.
- NEVER promise that the paper "will compile" or "is accepted"; arXiv's own processing and PDF preview decide.
- Do not state policy facts from memory; check the source in "Verify first". If a lookup fails, write
  `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| `.bbl` must be named like the main `.tex`; `.bib` is accepted | https://info.arxiv.org/help/submit_tex.html | Section "Include .bib or .bbl files" | `arxiv.bbl_name` |
| No on-the-fly figure conversion (EPS needs latex+dvips, PDF/PNG/JPG for pdflatex) | same page | Section "Figure inclusion" | `arxiv.no_figure_conversion` |
| Hidden files are deleted at announcement | same page | Section "Hidden files" | `arxiv.hidden_files` |
| Size limit and 34-megapixel image warning | https://info.arxiv.org/help/sizes.html | Read the page | `arxiv.size` |
| License options are irrevocable | https://info.arxiv.org/help/license/index.html | Read the page | `arxiv.license_irrevocable` |
| Endorsement rules (changed 2026-01-21) | https://info.arxiv.org/help/endorsement.html | Read the page | `arxiv.endorsement` |

## Procedure

1. Ask Intake items. Do not go on until you have the project path.
2. Compile locally from scratch and confirm the PDF is the final one. Tell the user to do this if you cannot.
3. Make a clean copy for upload, containing only files the paper needs (no templates, review letters, backups).
   Optional helper: `arxiv_latex_cleaner` from Google Research removes comments and unused figures
   (`pip install arxiv-latex-cleaner`; check its README for options).
4. Run: `python <skill folder>/scripts/arxiv_preflight.py <project folder>`
   Expected: a list of `error`/`warning`/`info` lines and a final `N files, X MB: E errors, W warnings` line.
   Exit 0 = no errors, 1 = errors, 2 = bad folder. Fix by this table, then rerun (max 2 loops):

   | Finding | Action |
   |---|---|
   | no `.bbl` and `.bib` missing | Upload the `.bib` or the compiled `<main>.bbl` |
   | `.bbl` name differs from main `.tex` | Rename `.bbl` to the main file's name |
   | case mismatch | Rename the file or the `\includegraphics` argument to match exactly; Windows/macOS hide this |
   | EPS with pdflatex | Convert to PDF and update the include |
   | private/working file, TODO/reviewer comments | Remove; the source is public |
   | hidden file/folder | Remove (arXiv deletes them at announcement and they may break the build) |
   | spaces/non-ASCII in file name | Rename |
   | `\today` in `\date` | Replace with a fixed date |

5. Hand the user the checklist they must do on arxiv.org (output contract). Read the Verify first rows for
   anything they ask about; do not answer from memory.
6. After the user submits: they must open the PDF preview and check it. For a later change, a replacement
   creates a new version; old versions remain public. Journal reference/DOI is added afterwards.

## Verification gate

`python <skill folder>/scripts/arxiv_preflight.py <project folder>` exits 0. At most 2 fix-and-rerun loops; then
report the remaining findings. Passing the preflight does not guarantee arXiv will compile the paper.

## Output contract

```text
Preflight: exit <0|1|2> - <E errors, W warnings> (script output; or "not run: reason")
Fixed: <list>        Still open: <findings>
User must do on arxiv.org: choose category (endorsement if first time in a category), license (irrevocable),
  title/authors/abstract/comments, open and check the PDF preview, then submit
Policy facts used: <fact -> source URL, checked date> | [UNVERIFIED: ...]
Not checked: <e.g. venue preprint policy, whether the user holds rights to all figures>
```

## Stop and escalate

| Situation | Action |
|---|---|
| Source contains patient data, embargoed results or third-party figures without permission | Stop; tell the user not to post them |
| Double-blind venue under review | Tell the user to check that venue's preprint rule before posting |
| User wants to delete or hide a posted version | Say versions remain public; only arXiv admins can act; point to arXiv support |
| Paper over the size limit | Do not strip figures; point to arXiv's oversized-submissions page |
| User asks you to submit for them | Refuse; they must submit while logged in |

## Worked example

Input: "arXiv says my figure is missing. Folder: `C:\papers\drought`. Main file `main.tex` has `\includegraphics{Fig1}`; the file is `fig1.pdf`."

```text
$ python scripts/arxiv_preflight.py C:\papers\drought
error   main.tex: case mismatch: \includegraphics{Fig1} but the file is 'fig1.pdf' ...
1 errors
```

Output: rename the argument to `fig1` (or the file to `Fig1.pdf`), rerun until exit 0. Status: fixed, not
verified by arXiv. User must check the PDF preview.

Unverified case: "What is the exact size limit right now and does a 60 MB upload pass?" Read the sizes page;
if it cannot be fetched, answer: "[UNVERIFIED: could not reach info.arxiv.org/help/sizes.html]. A 2021 support page
said 50 MB; confirm before relying on it. Exceptions exist via arXiv support."

## Known traps

- Passing a biblatex `.bbl` made by a different backend or version than arXiv's fails; upload the `.bib` instead (2026-12-18).
- arXiv does no figure conversion during processing; `-eps-converted-to.pdf` files from your build are not a substitute (2026-12-18).
- Hidden files may work in preview but are deleted on announcement (2026-12-18).
- Endorsement: since 2026-01-21 an institutional email alone no longer suffices for new authors (2026-12-18).
- An old tip to add `\pdfoutput=1` is not in arXiv's current TeX help; do not present it as a requirement.

## Related skills

| Skill | Switch when |
|---|---|
| `bibtex-hygiene` | The .bib has duplicate keys or missing fields |
| `venue-templates` | You need the journal's or conference's LaTeX template |
| `journal-selection` | The user has not chosen a venue |
| `citation-verification` | References must be verified before posting |
| `reproducibility-statement` | Code and data links for the Comments field |
