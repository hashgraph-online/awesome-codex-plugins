---
name: reference-manager-interop
description: Convert a reference library between BibTeX/BibLaTeX (.bib), RIS (.ris) and CSL-JSON (.json) and check that nothing was lost, with a round-trip checker. Use when moving a library between Zotero, Mendeley, EndNote, JabRef, Paperpile or Overleaf, when a RIS/BibTeX export must become a .bib or CSL-JSON file, when setting up an auto-updating .bib from Zotero, or when rendering citations with a CSL style in Pandoc or Quarto. Not for checking that citations are real or correct (use citation-verification), cleaning a .bib file (use bibtex-hygiene), or Zotero API scripting (use pyzotero).
license: MIT
compatibility: Python 3.9+ standard library for scripts/convert_refs.py and scripts/check_roundtrip.py. Pandoc 2.11+ only for rendering. No network access needed.
metadata:
  version: '2.0'
  category: literature-review
  maintainer: Kalaris Labs
  author: Kalaris Labs (Sayan Chowdhury)
  last-reviewed: '2026-12-18'
  review-interval-days: '180'
  status: active
  tags: Zotero, Mendeley, EndNote, JabRef, BibTeX, RIS, CSL-JSON, Pandoc, Quarto, Overleaf, reference manager
---

# Reference Manager Interoperability

Reference managers exchange libraries as files. Conversion is lossy, so the job is: convert with the
bundled script, then prove with the checker that the count, DOIs, years, authors and titles survived.
Only two scripts exist: `scripts/convert_refs.py` and `scripts/check_roundtrip.py`. Do not name or invent others.

## When to use / when not

- Use to convert .ris, .bib/.bibtex and CSL-JSON in any direction, and to verify the result.
- Use for migration advice between Zotero, Mendeley, EndNote, JabRef, Paperpile, Overleaf.
- Not for "do these references exist": use `citation-verification`.
- Not for fixing keys, duplicates or capitalization in a .bib: use `bibtex-hygiene`.
- Not for calling the Zotero Web API: use `pyzotero`.

## Intake

| Input | Why | If missing |
|---|---|---|
| Source file (path) and its format | Chooses the converter direction | Ask; infer from extension only if unambiguous |
| Target format or target tool | Chooses the output | Ask. Default for LaTeX: .bib. Default for Pandoc/Quarto: CSL-JSON |
| Citation style (journal name) for rendering | Needs the exact .csl file | Ask; never guess a style file |

## Rules

- MUST convert with `scripts/convert_refs.py` and MUST run `scripts/check_roundtrip.py` on the result.
- MUST report counts before and after, taken from script output.
- NEVER say attachments (PDFs), notes or tags were converted. They are not carried by these formats.
- NEVER invent script names, flags, menu paths or tool versions. Use only those in this file or `--help` output.
- Do not state Pandoc, Zotero or plugin behaviour from memory; use the rows in "Verify first". If a lookup fails,
  write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| `--citeproc` is built into Pandoc (2.11+); `pandoc-citeproc` is obsolete | pandoc.org/MANUAL.html | `pandoc --version`; if below 2.11, tell the user to upgrade | `pandoc.citeproc_builtin` |
| Default style when no `--csl` is given | pandoc.org/MANUAL.html | Chicago author-date | `pandoc.default_csl` |
| Auto-updating .bib needs the Better BibTeX add-on | retorque.re docs | "Keep updated" appears only with the "Better BibTeX" export format | `bbt.keep_updated` |
| Journal CSL file exists | the user's journal page or the CSL style repository | Download the exact file; ask if unsure | - |

## Procedure

1. Confirm source path, source format and target format (Intake). Do not go on until all three are known.
2. Count the source. Run the conversion:
   `python scripts/convert_refs.py library.ris references.bib`
   Expected: `converted N references: ris -> bib (references.bib)`. Use `--from`/`--to`
   (`bib`, `ris`, `csljson`) when extensions are ambiguous. Exit 2 means the source could not be parsed: stop and report.
3. Verify the conversion:
   `python scripts/check_roundtrip.py library.ris references.bib`
   Expected: `N -> N references: PASS`. Each `FAIL` line names the kind (`count`, `missing`, `doi`, `year`,
   `author`, `title`, `container`, `duplicate-key`) and the reference.
4. Fix by decision table, max 2 loops:

   | Finding | Action |
   |---|---|
   | `count` / `missing` | Look for the entry in the source; report the entry. Do not edit by hand silently |
   | `duplicate-key` | Rename keys in the target only if the manuscript does not cite them yet |
   | `title` / `container` | Show the source and converted text side by side to the user |
   | `author` | Check particles (van, de) and corporate authors by hand; list them |

5. If the target is Pandoc/Quarto, render with the user's exact style file:
   `pandoc paper.md --citeproc --bibliography references.json --csl journal.csl -o paper.docx`
   Without `--csl` Pandoc uses Chicago author-date, so say so.
6. Give migration notes only from the table in "Tool recipes", then fill the output contract.

## Tool recipes

- **Zotero to LaTeX, auto-updating:** install the Better BibTeX add-on, right-click the collection,
  Export, choose format "Better BibTeX", tick "Keep updated". The plain "BibTeX" format has no such option.
- **Any manager to another:** export in the richest format the source offers (CSL-JSON or RIS), convert if needed,
  import, then run the checker. PDFs and notes must be moved separately.
- **EndNote:** export RIS (check the output-style menu in your version [UNVERIFIED: exact menu wording]).
- **Overleaf:** upload the .bib. For a live link, use the Overleaf integration your manager provides [UNVERIFIED].

## Verification gate

`python scripts/check_roundtrip.py <source> <converted>` exits 0. At most 2 fix-and-rerun loops; then deliver
with the remaining findings listed.

## Output contract

```text
Converted: <source> (<fmt>, N refs) -> <target> (<fmt>, M refs)
Check: check_roundtrip.py exit <0|1> - <PASS | list of findings>
Status: verified | unverified (check not run: reason)
Not carried over: attachments, notes, tags, <anything else the findings showed>
Not checked: <e.g. citation style rendering, correctness of the references themselves>
```

## Stop and escalate

| Situation | Action |
|---|---|
| Parse error (exit 2) from `convert_refs.py` | Report the error; ask for a fresh export, likely UTF-8 or truncated |
| Count differs and the missing entries are not recoverable | Stop; do not deliver the file as complete |
| User wants attachments or annotations moved | Say these formats cannot carry them; point to the manager's own sync |
| User asks whether a reference is real or its metadata is right | Hand over to `citation-verification` |
| Journal style file not available | Ask for it; do not approximate by editing another style |

## Worked example

Input: `mendeley.ris` with 3 entries, target `refs.bib` for Overleaf.

```text
$ python scripts/convert_refs.py mendeley.ris refs.bib
converted 3 references: ris -> bib (refs.bib)
$ python scripts/check_roundtrip.py mendeley.ris refs.bib
3 -> 3 references: PASS
```

Output: `Converted: mendeley.ris (ris, 3 refs) -> refs.bib (bib, 3 refs)`, `Check: exit 0 - PASS`,
`Not carried over: attachments, notes`.

Unverified case: "Convert my EndNote library file `Library.enl` to .bib." The `.enl` file is a proprietary
database, not a supported input. Output: "Not converted. Export RIS from EndNote first, then I convert it.
Status: cannot do."

## Known traps

- The converter drops BibTeX brace protection in titles (`{CRISPR}` becomes `CRISPR`), so BibTeX styles may
  lowercase acronyms; re-add braces by hand where it matters (checked 2026-12-18).
- Pandoc `--bibliography` alone does not format citations; `--citeproc` is required (Pandoc manual, 2026-12-18).
- Pandoc before 2.11 needs the external `pandoc-citeproc` filter; from 2.11 it is built in (2026-12-18).
- Auto-export "Keep updated" is missing when the plain Zotero BibTeX format is chosen; it belongs to Better BibTeX (2026-12-18).

## Related skills

| Skill | Switch when |
|---|---|
| `bibtex-hygiene` | The .bib has duplicate keys, bad capitalization or missing fields |
| `citation-verification` | You must confirm the references exist and match |
| `citation-management` | Choosing a manager or a citation workflow |
| `pyzotero` | Reading or writing a Zotero library through its API |
