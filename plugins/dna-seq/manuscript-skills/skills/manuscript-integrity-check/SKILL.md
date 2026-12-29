---
name: manuscript-integrity-check
description: >-
  Review a manuscript for concrete scientific and submission problems, at low author burden: unfinished
  content, claims beyond their evidence, numbers and statistics that do not add up, detail in the wrong
  section (results in the Introduction or Methods), venue requirements, and upload files that leak comments,
  hidden text, secrets or metadata. Use for an audit, submission readiness, or a numbers, section or upload
  check. Use manuscript-reference-check for citations and source support, manuscript-reporting-check for
  reporting guidelines, availability and statistics reporting, manuscript-peer-review for simulated
  referees, manuscript-reviewer-response for real referees, manuscript-prose-edit for language editing,
  manuscript-story for flow and motivation, manuscript-journal-select for journal choice,
  manuscript-journal-adapt for venue formatting and AI-use statements, and manuscript-policy-fit for
  clinical, ethics, privacy and regulatory scope, including authors' voluntarily public genomes or
  biomedical data.
---

# Manuscript integrity check

Help the authors publish a sound manuscript in a suitable journal with the least avoidable work. Read
`references/author-priorities.md` for the shared priorities, scope and disclosure rules, and in particular
its sections on [authors first, journals second](references/author-priorities.md#the-author-decides-authors-first-journals-second),
[ordering the work by stage](references/author-priorities.md#order-the-work-by-when-it-can-be-done) and
[writing for the authors](references/author-priorities.md#writing-for-the-authors): the report follows all
three. This skill finds checkable problems, and what it changes follows the plugin-wide
[`edits` setting](references/author-priorities.md#scope-iteration-and-review): under `apply` (the default) and `conservative`, the
routine and registry-settled corrections and the corrections a **confirmed** finding's evidence settles (a number
the project's files settle, a corrected citation, a claim narrowed by rewording to what the evidence shows) are
applied, shown before and after in the chat and recorded; changes no confirmed finding requires are proposals;
`propose` applies nothing; `apply` also applies substantive improvements; `none` is report only, with every
request a review. The held decisions in that section stay
the authors' under every setting. Referee judgement (is the contribution enough, which comparison would a referee
demand) is `manuscript-peer-review`'s.

Apply the requested task across the whole paper unless the author specifies a narrower scope.
Follow the shared [workflow controls](references/author-priorities.md#scope-iteration-and-review)
for requested section or stage review, before/after comparisons and optional interviews.

Before work, follow the shared [project setup and run-output contract](references/project-workflow.md): resolve saved manuscript-project choices, ask only missing first-use questions, and retain this skill’s report, evidence and failures in its subfolder of the linked run (`RUN/manuscript-integrity-check/`, findings prefix `IC`). End with the [end-of-stage checklist](references/project-workflow.md#end-of-stage-checklist). This applies to direct invocations too.

## Ground rules (read before anything else)

1. **Improve publication prospects.** Concentrate on evidence, clarity, fit and actual submission barriers.
   Style and detector signals do not establish authorship or misconduct. Do not invent compliance or
   suggest changing prose merely to obtain a detector score.
2. **Keep review and editing distinct.** For a review-only request:
   - each finding quotes the passage it concerns with its section, says **what is wrong**, **which rule**
     (with its page and the date it was read), and **what kind of change** ("cut the phrase", "give the
     measured number from Table 2", "add the DOI after checking it at https://doi.org/10.xxxx");
   - mechanical fixes are fine to write out in full: a corrected DOI, a deleted chatbot leftover, a missing
     identifier, a reference entry rebuilt from Crossref metadata;
   - do not replace paragraphs unless editing is also requested. For authorised edits, use the prose-edit
     skill's content-preservation contract and apply the selected venue's disclosure exemptions;
   - preserve existing revision markers, but do not audit provenance or create a ledger unless requested;
     `manuscript-revision-marks` lints them and lists the prose no review round has touched.
     A later human edit does not automatically resolve a journal's restriction on earlier AI drafting.
3. **Never invent a source.** Verify suggested citations against authoritative records, using an available
   DOI, PMID, arXiv identifier or primary publisher/library record. Reuse a current verification of an
   unchanged reference; do not demand an identifier that the work does not have.
   If you could not verify it, say so and what you tried. A failed lookup does not establish fabrication; try
   an alternate authoritative record when the citation matters.
4. **A check that could not run did not pass.** Say in the report that it could not be checked and why
   (offline, paywalled, no figures supplied); `not_assessed` (the shared record, the availability and package
   checks) and `not_checked` (the scan's retraction and lookup states) are words for the record and the script
   JSON, not for the authors. Detector-style signals (vocabulary density, em-dashes) are risk indicators, never
   evidence of AI authorship; COPE and ICLR both warn against acting on them without proof.
5. **Verify applicable policies.** The reference notes are dated research, not universal rules. Before
   treating an obligation as binding, verify the selected journal, article type and submission stage
   against a current primary source using available tools. Reuse a current check in the same task. If
   access fails, label the rule unconfirmed and continue other work; do not make the author retrieve every
   blocked page. SECONDARY items and vendor claims do not establish requirements.
6. **Separate rules from verifiability.** Use `references/requirement-checkability.md` for policy
   decisions. Check observable submission artifacts; distinguish them from author-reported process,
   editorial judgement and unknown enforcement. The author decides how to handle a policy conflict;
   report their chosen disposition and continue without treating journal policy as an assistant veto. In
   the report, a conflict between what the authors did or asked for and a journal's policy (an AI-drafting
   ban, for example) is one sentence among the decisions for the authors, never a required fix or a blocker.

## Inputs to use when relevant

Use existing context first. A focused check does not need every input below.

- **The manuscript**: the source the authors edit (Markdown, LaTeX or text; convert `.docx` or a Google Doc
  export with `pandoc -t gfm`), revision markers left in. Step 7 uses the files that will be uploaded.
- **What AI did**, when a disclosure or policy decision depends on it: the authors' account, not git (a
  co-author trailer often marks automation; `scan.py --git` counts are a question for the authors).
- **Target venue(s)**, inferred from the text, the folder or the conversation; a general review can proceed
  without one.
- **Paper type and study design**: a system or tool, a finding, or an evaluation; the design keys in
  `references/manuscript-record.md`; and whether AI produced scientific content (AI-assisted coding alone does
  not make a conventional study an AI-scientist benchmark). This decides which steps apply.
- **The shared record** (`references/manuscript-record.md`): if `manuscript-record.yaml` exists, read its
  venue, designs, claims, completed checks and open issues first; reuse a check whose `manuscript_sha256`
  (the file's sha256, e.g. `sha256sum PAPER`) is unchanged, and say so. Afterwards record your checks and
  hand on open issues with a `route`. Create it only when the work spans several sessions or the authors ask.

## Workflow

Select the steps the request needs and run each once over unchanged material. Script outputs that only feed
the report belong in this skill's run folder, `RUN/manuscript-integrity-check/` in the commands below (`RUN` is the
run directory `runs.py start` printed); the `reports` setting controls presentation in chat, and a full list the
authors are to open goes beside the manuscript ([where files go](references/author-priorities.md#where-files-go)). Paths are relative to this skill's directory: `scripts/`
holds `scan.py`, `number_check.py`, `code_claims.py`, `section_roles.py`, `hygiene.py`, `precommit.py` and `settings.py` (the plugin-wide settings); `venues.py`, `policy_watch.py` and `ai_use.py` are in
`../manuscript-journal-adapt/scripts/`, and the other skills' scripts are in their own `scripts/` folders.

| Request | Steps |
|---|---|
| Full submission audit | 1 to 7, as relevant to the paper and venue |
| "Check our numbers" (values, arithmetic, p-values) | 3 (`number_check.py`) |
| Statistics reporting (n per analysis, tests, intervals) | `manuscript-reporting-check` §4 (also part of Step 4) |
| "Are the claims overstated?" | 5 |
| "Is each detail in the right section?" ("the Introduction reads like Methods") | 5, its last part (`section_roles.py`) |
| "Anything we shouldn't upload?" | 7, and 1 offline for leftovers |
| Citations only | `manuscript-reference-check` |

A full audit runs at least Step 1 with `--online`, claim support for the load-bearing claims (Step 2),
`number_check.py` (Step 3), and Step 4's reporting work: `../manuscript-reporting-check/scripts/check_availability.py
PAPER --online` and that skill's statistics-reporting review (its §4) of the analyses the claims rest on. Whatever
could not run goes in the report's list of what could not be checked, with what it leaves open. When the authors
say they are about to submit, pass `--final` to `scan.py`, `check_availability.py` and `hygiene.py`, so the
end-stage items count. A narrower request runs only what it needs.

Exit codes, for reading a run (none of them is a verdict on the paper): `scan.py` 0 no blocker among the counted
findings and, with `--online`, every lookup answered (major and minor findings may remain), 1 a blocker, 3 no
blocker but a lookup did not answer, 2 usage; `number_check.py` 0 no major or minor candidate (informational ones
may remain), 1 at least one, 2 usage; `hygiene.py` 0 nothing that counts now, 1 text hidden for AI reviewers or a
leaked secret (with `--final`, any blocker or major finding), 2 usage; `precommit.py` 1 when the hook fails, 0
otherwise.

### Step 1: mechanical scan

```bash
uv run --script scripts/scan.py PAPER.md --venue <venue-key> --md RUN/manuscript-integrity-check/scan.md \
    --json RUN/manuscript-integrity-check/scan.json
```

`scan.md` opens with what needs action and stays short; the findings about single reference entries, each
correction and the table of entries go beside it to `scan.references.md`, read when a count calls for it.

Add `--online` only when the request covers references (a full audit, a citation check): it resolves every DOI,
PMID and arXiv id, compares titles and authors, then journal, year, volume and pages, records retraction status
and flags preprints since published or withdrawn (`../manuscript-reference-check/references/identity-checks.md`).
A detail a registry settles (one differing year, a shortened title, an author list, a preprint since published) is
counted under "Corrected, or ready to apply", never listed as a problem; it is applied only when two sources agree
(Crossref and Europe PMC, say), otherwise kept as a suggested repair. `--venue KEY` checks length limits;
`--git` only when the authors ask. With `--online`, unidentified reference entries are searched by their text
(`--search-unidentified`, on by default); that sends bibliographic strings, not the manuscript, to Crossref.
Turn it off with `--no-search-unidentified` only when the authors ask. It also opens each link written in the text
(a viewer, an accession); `--no-links` keeps the lookups to the reference list, for a draft whose links are private.
Run `uv run --script ../manuscript-story/scripts/comprehension.py scan PAPER.md` beside it for abbreviations never spelled out,
and give them as one minor finding. The scan finds chatbot leftovers, placeholders (also in HTML comments), missing
declarations, AI mentions without a disclosure, citation mismatches, overclaim words, stock and tortured phrases,
vocabulary densities, percentages that disagree with their counts and Abstract figures that never reappear (a
missing software archive is only a hint for `manuscript-reporting-check`). It reads Markdown, LaTeX (with the
`.bib` it uses) and plain text. Its Markdown groups the findings under the four stage labels of The report and
treats the paper as work in progress: the end-stage items (statements, archives, placeholders) are listed last
and left out of its readiness line and exit code; a template fill-in such as "[Author name]" or "[Insert Figure 2
here]" is a placeholder for that last step, not chat residue. Add `--final` only when the authors say they are
about to submit, and those items count too. Exit code 1 means a blocker candidate among the counted findings; 0
means none and, with `--online`, every lookup answered; 3 means no blocker, but a lookup did not answer, so the run
cannot be called clean. Read every serious and important finding in context and omit false positives (a module named "Superhuman", "discovery" as a
software term). Severities, stages and the readiness line are provisional: the report judges readiness itself
(see The report).

For claims beyond their evidence, also run `uv run --script ../manuscript-prose-edit/scripts/guard.py PAPER.md
--summary`: it lists each title, Abstract or Conclusions sentence that claims more than the body sentences about
the same thing (a cause where the Results report an association, "in all patients" for one cohort), or leaves out a
scope, limit or null result the body states. Quote both sentences in the report under "Fix now"; a summary sentence with no close body sentence is only a passage to reread. One listed under `missed_threshold` rests on a body sentence with a p above 0.05 or a result re-read at a looser level ("a trend", "at the 90% level"): read whether the summary states that result as found. AI mentions, style counts and absent generic declarations are not by themselves a submission
barrier.

Script line numbers count lines of the source file. In a file that keeps each paragraph on one line they name a
paragraph, and in LaTeX a reference finding may point at a line of the `.bib`; either way, locate the finding by
quoting the sentence (or naming the entry by first author, year and key) and give the line only in parentheses.

Length against a venue limit is approximate. The abstract count takes every word from the Abstract heading to
the next heading, so in a structured abstract it includes the part labels and the Availability, Contact and
Supplementary lines (the scan also gives the words after each label, so leave out the parts the journal does not
count); in LaTeX it also counts command names. The body count takes every word before the reference list, with
the abstract, title, author block, headings, tables, captions and declarations included, HTML comments removed
and separate supplementary files not read. Journals usually count less (many leave out tables, legends and
references), so treat both as upper estimates and check the journal's own counting rule before asking for cuts.

### Step 2: references

Use `manuscript-reference-check`, reusing its recorded result for unchanged references. Step 1's `--online` scan
is that skill's part 1 (identity and citation consistency, the same `scan.py`): it reads Step 1's
`RUN/manuscript-integrity-check/scan.json` instead of scanning again, and runs its part 2, claim support: locate the
passage behind each claim the paper rests on (borrowed numbers first), run
`../manuscript-reference-check/scripts/support.py` on those quotes (with `--cache-dir
RUN/manuscript-reference-check/sources`) and read them as its protocol says. Report a borrowed number as the source
states it.

### Step 3: numbers and statistics

```bash
uv run --script scripts/number_check.py PAPER.md --md RUN/manuscript-integrity-check/numbers.md \
    --json RUN/manuscript-integrity-check/numbers.json
```

It finds one quantity stated with different values across sections (sample sizes, headline metrics), means and
SDs impossible for whole-number data with their n (GRIM, GRIMMER, percentages of n), p-values that disagree with
their t, F, χ², r or z and df (the script calls it "gross" when significance at α flips), table column totals that
disagree with their cells, and SEMs that disagree with SD/√n; results it cannot read are listed as not checked.
Read `references/number-checks.md` first (coverage, legitimate explanations). Every script result is a
candidate: check it against the project's files and data before anything goes to the authors (the result table or
run log behind the number, the code that computes it, the n the analysis used). What they settle is a confirmed
finding with its arithmetic and source, corrected under `edits` like any confirmed finding, or a dismissed
candidate; only a provenance question the files leave open (which n a value was computed over, which run a table
reports) goes to the authors, in the one batch of questions at the end. Never call a candidate an error or
misconduct, and describe each check by what it tests, its name in parentheses ("a mean of 3.50 is impossible for
whole-number answers from 19 people, since 66/19 = 3.47 and 67/19 = 3.53 (GRIM test)").

**Design constants need a reason.** Every threshold, cut-off, count of agreeing runs, count of categories or
tuning factor ("at least 4 of 7", "the outermost 1%", "a factor of 0.9", "nine labels mapped to three") says where
its value comes from: a citation, a calibration in the paper or the supplement, a convention or default, or that
the authors chose it, with how much the results move when it changes. A purpose ("because the score is then off
scale") says why there is a threshold, not why it is this one. The script lists the sentences outside the
Abstract, Introduction, Results and Discussion that set one with no such reason beside them (`constant`), in whatever the
paper calls its methods ("Implementation", "Algorithm"); read the design sections for the ones it misses (a
weight or a penalty written as a bare number). A constant without a reason is a finding whose fix is a fact only the authors have, so it is a question
for them in the one batch at the end, never a reason you supply: referees read an unexplained constant as
overfitting, and a co-author who cannot say where it came from cannot defend it. Checking a constant's
arithmetic is not the same check.

A software or benchmark paper often has nothing the script can test (no means of whole-number data, no test
statistics, no SD column), and an empty result is then "nothing to test", not a clean result. Recompute by hand
from the printed values, as [benchmark arithmetic](references/number-checks.md#benchmark-arithmetic-by-hand)
describes: each ratio from the two numbers it divides (and whether it is a ratio of medians or of means), each
mean, SD and SEM from the listed runs, stage times against the total, and counts against the rows they summarise.
Put what disagrees under "Fix now" with its arithmetic, and say in one sentence what you recomputed and found
consistent.

Before reporting a number that matches no table, or a quoted version or software behaviour, look in the
project's own files when the paper has a repository: benchmark result tables, run logs, `pyproject.toml` or
release tags, the code that writes the output. Report what they settle and why the text differs (a figure
from a wider set of runs than the table it cites, a version later superseded), as the
[project check](references/author-priorities.md#check-the-project-before-asking) describes. A value read from the
project goes into the paper only when it is tied to the run or release behind the results (the tagged release, the
benchmark's run log, the commit the paper cites); otherwise it is a proposal that quotes its source. Ask the
authors only what the files leave open.

Before treating different benchmark values as a contradiction, establish that they describe the same
round, inputs, reference and metric definition. When those identifiers are unclear, trace the table's
introduction through relevant Git history or run records. An older committed corpus may describe a
preparation round that a later table deliberately replaced. A commit message can establish that intended
distinction; it cannot validate results without their raw outputs. Report a missing reproducibility
archive separately from a demonstrated numerical error, and never substitute an older round's values
merely because those are the files available.

When the paper describes an input file differently from the project's records (another caller version,
other record counts), check first whether the benchmark used the file the paper cites at all: a different
genome, or a different export of it, explains every number at once. A deposited VCF's header settles the
caller, its version and the build without a full download: read its first 300 lines (any shell, Windows
included; `curl -sL URL | gzip -dc | head -n 300` does the same in a POSIX shell):

```bash
uv run --no-project python -X utf8 -c "import gzip, itertools, sys, urllib.request as u; sys.stdout.writelines(itertools.islice(gzip.open(u.urlopen(sys.argv[1]), 'rt', errors='replace'), 300))" URL
```

The paper's description of what the software ships is checked against the project's data as well as its
code: what each module or dataset contains and was built from (its spec, curation notes, source tables),
which reference panel and release a score or percentile uses, the defaults a user gets (`modules.yaml`, the
settings the interface starts with). A description the files contradict is a "Fix now" finding with the
file and line that settle it; one the files cannot settle is a question for the authors.

**Each claim about the software on its own, with its file and line.** When the run can read the paper's code (a
code root, a checkout, a deposited archive), every
sentence that says what the software does is checked against the code and goes in
`RUN/manuscript-integrity-check/code-claims.yaml`, whatever the verdict: which step joins or filters what and
how, the defaults a user gets, how a reported number was measured, which repository or package holds which
part, a version. When the paper names a repository the run cannot read, there is no ledger: one "Not checked"
line names the repository and the kinds of claim that would need it. One entry per claim, with:
- the claim quoted verbatim from the manuscript;
- `where` the text places it (the step, join or stage), because the evidence is that step's code: a memory limit
  on the Ensembl join does not support a sentence about the module joins;
- the kind (`behaviour`, `default`, `measurement`, `availability` or `version`) and the verdict (`matches`,
  `differs` or `not-settled`, the last two with `why`);
- for `matches` or `differs`, the file, line and quoted code that settle it.

Clearing a claim needs the same evidence as contradicting it, so never clear several in one line. Trace each
reported measurement (a runtime, a peak memory, a count) to the code that took it, the timer, memory tracker or
benchmark script, and say what that code can show: a tracker that reads memory between steps gives no sampled
peak. A measurement the repository holds no code for is a number whose method the paper does not report, a finding
of its own. Check each repository, package or service the availability table or the text names against the
dependency files: `scripts/code_claims.py deps CODE` lists what each manifest declares, with its line and source.
Then run

```bash
uv run --script scripts/code_claims.py check RUN/manuscript-integrity-check/code-claims.yaml --code CODE \
    --manuscript PAPER.md --findings RUN/manuscript-integrity-check/findings.json
```

and fix what it lists until it passes. It refuses a claim that is not a verbatim quote or runs over more than one
sentence, evidence whose quote is not at the line given (it names the line where the quote is), a measurement
settled without the code that took it, an availability claim settled without the dependency file, and a dismissal
that clears a passage against the code without naming its one ledger entry (`"claims": ["CC4"]`). Each `differs`
entry becomes a finding with its evidence; a `not-settled` one is a question only the authors can answer.

### Step 4: reporting, availability and venue requirements

Ethics, privacy, clinical-scope and regulatory applicability (including authors' own public genomes) are
`manuscript-policy-fit`'s; a human-data mention or a missing declaration alone does not mean new approval.

Use `manuscript-reporting-check` for the reporting guidelines of the study design
(`../manuscript-reporting-check/scripts/guidelines.py`), data, code and software availability
(`../manuscript-reporting-check/scripts/check_availability.py --online`) and, in a full audit, its
statistics-reporting review (its §4: n per analysis, tests, corrections, intervals, versions and seeds) of the
analyses the claims rest on, reusing Step 3's numbers check for the arithmetic; keep only the venue's requirements
here.

Look the venue up, with its notes in `references/journal-policies/` and `references/publisher-policies.md`
(journals) or `references/venues-and-preprints.md` (arXiv, bioRxiv/medRxiv, ML conferences), then re-check the
live page (ground rule 5; `policy_watch.py` shows whether its AI passages moved since they were last read):

```bash
uv run --script ../manuscript-journal-adapt/scripts/venues.py show KEY
uv run --script ../manuscript-journal-adapt/scripts/policy_watch.py check --venue KEY
```

Then check the items in `references/venue-requirements.md`: an AI-use statement in every place the venue asks,
with only the fields it requires (report gaps; `manuscript-journal-adapt` drafts and places it), no AI author
or AI output cited as a source, required availability statements, length and structure limits
(`over_limit_return` in `venues.yaml`), costly validation requirements as an early feasibility question for the
authors under their budget (`manuscript-journal-select` for alternatives), figure rules and preprint overlap. A
required comparison with existing methods is judged by what every benchmark in the paper actually compares
against (`references/claim-evidence.md`, improvement over existing methods), never by whether the baseline was
the authors' own earlier system. When `policy_watch.py` cannot reach the page, follow the shared route order in
[when a page blocks automated reading](references/author-priorities.md#when-a-page-blocks-automated-reading) (a
web-fetch tool, a headless browser, the authors' own browser when a browser-control tool is connected, then an
archived copy labelled with its date), and say which copy each quoted rule rests on. A page read through a browser
is recorded for the next run with `policy_watch.py record` (its `--help` gives the arguments).
Scope, length, structure and the abstract format go under "Once you have chosen the journal"; the AI-use
statement, declarations, archives and the data availability statement go under "Before submission, once the
code is final". Without a chosen venue, skip the venue lookup and say which checks wait for the choice.

### Step 5: claims and calibration

This step owns claim calibration; `manuscript-peer-review` reuses its result. Use `references/claim-evidence.md`:
list the load-bearing claims (reuse `claims:` in the record), give each its type and rungs, find its evidence,
and report only claims above it, with the smallest remedy: narrower wording the authors decide, the supporting
evidence, or a venue for the narrower claim. Describe the gap in plain words ("the sentence says numeracy caused
better comprehension; the study measured a correlation in one sample"); its name from the reference file
(association to causation, surrogate to outcome, sample to population) may follow in parentheses. "First",
"novel" and "only" follow
[priority and absence claims](../manuscript-reference-check/references/claim-support.md#priority-and-absence-claims).
Leave calibrated claims and stated non-claims alone. Report stock phrases and vocabulary density only when they
impair clarity or break the house style (CLAUDE.md / AGENTS.md).

**Each stated limit with its cost.** A limitation names a risk and what it costs the reader who meets it. List every
limit the paper states (in a Limitations section, a caveat, a "does not" or "is not" sentence about the method, a
known case it mishandles) and, for each, ask what happens to a user or a result when it applies, and whether the
text says so. One that names the case and not its consequence ("a GRCh37 file would be joined at GRCh38 coordinates
without a warning"; "an indel written differently is not matched") is a problem, `minor`, asking for the
consequence in one clause (wrong scores for every variant whose position moved; a missed variant counted as
absent), from the paper's own results or code where they show it; a cost only the authors can size is the
proposal's question, never a guess. Without it a reader is left asking "how bad is that?"

**A claim you could not check is a problem, not only a line in the report.** A load-bearing claim (Step 2's) or a
claim of what the software does or works with that no check of this run could confirm (a client list nobody tried,
a feature the code does not show, "both engines compute the same score" with no pointer to where it is shown) is
raised as a problem, `major` for a load-bearing claim, else `minor`, quoting it, saying what was tried and asking
for one of: where the paper or its supplement shows it, a narrower wording (the clients tested, "designed to"), or
removal. A claim listed only under what could not be checked reaches the co-authors unanswered. A check that could
not run for want of access (a paywalled source, a server offline) stays in that list.

**Each detail in its section.** A claim reads differently where it stands: a speed-up in the Introduction
without the setup that makes it fair, or a classifier's accuracy that only Methods report, misleads a reader or
hides from one. List the candidates, then read each against the shared
[section roles](references/section-roles.md):

```bash
uv run --script scripts/section_roles.py PAPER.md --md RUN/manuscript-integrity-check/section-roles.md
```

It lists procedure and measured results in the Abstract and the Introduction (feature lists included), results
in Methods, procedure-only paragraphs in Results and numbers first stated in the Discussion, with the section
each usually belongs in. A candidate is a passage to read, not a finding: a methods-last layout, a software
paper's mixed sections or a rule stated with its threshold can make it right where it is. Report what is
misplaced as *Misplaced detail*, with the section it moves to and what stays behind (a rounded figure and a
pointer), and read the Introduction's contributions for their framing: a tool built on a public data source is
described by what it adds to the source, never by a cleaned copy of it alone. Moving a detail changes no number and no
caveat.

### Step 6: AI-generated science (only when AI produced scientific content)

Use only the claim-relevant parts of `references/ai-science-design.md`. Distinguish an evaluation of an
AI system from a biological finding obtained with AI assistance. Do not prescribe pre-registration,
extra cohorts, fixed run counts, ablations or human-rating studies as a package. When evidence is
insufficient, identify the inference at risk and offer narrower wording or an appropriate venue as well
as additional work. Ask authors for new analyses only when the missing evidence warrants them.

### Step 7: submission package

```bash
uv run --script scripts/hygiene.py submission/ --md RUN/manuscript-integrity-check/hygiene.md \
    --json RUN/manuscript-integrity-check/hygiene.json            # add --final when the authors are about to submit
```

Run it on the files that will be uploaded (directory, archive or files) after the last edit, with `--final`. On a
draft with no upload files yet, run it once on the current source and supplementary folder for the two findings
that are urgent at any stage (below), and say it must run again on the final files. A folder inside the inputs that
will not be uploaded (third-party pages kept for a benchmark, downloaded sources) is left out with `--exclude
FOLDER` (a folder or a glob, repeatable); the report lists it as not assessed. It finds LaTeX
comments and commented-out blocks with content, hidden text and prompts aimed at AI reviewers (a blocker,
whoever added it), secrets (masked), local paths, editable Google Docs links, EXIF GPS and author tags in
figures, revision marks left in an upload file (the venue receives the clean copy, never the marked master), and
with `--anonymous --author NAME` self-identifying text. PDFs without poppler and figures without Pillow are not
assessed. Read `references/submission-package.md`. What happens next follows `edits`, with one timing rule: cleaned
copies of the upload files are made only when the authors say they are about to submit (never on a draft, where
they would go stale), and the originals are never rewritten for it; text hidden for AI reviewers is removed from
the master under `edits` at any stage. These findings belong to "Before submission, once the code is final", with
two exceptions that go under "Fix now" whatever the stage: hidden text addressed to AI reviewers, and a leaked
secret. A leaked key is the one thing the authors must do themselves: revoke it, since deleting it from the file
does not undo the exposure; say so once.

### Referee judgement and revisions

For independent reviewer passes or a simulated referee review, use `manuscript-peer-review`: its quick pass
runs a desk editor and a reviewer of evidence and statistics in isolation, each point quoting the manuscript and
checked against it before it is merged here. In the report, say in plain words which reviewer raised a point
("the simulated statistics reviewer"), not the internal role name. For real referee reports, use
`manuscript-reviewer-response`; rerun Steps 1, 3 and 7 on the revised files.

## The report

Return a concise report written for the authors; save a separate file when requested or established by the
project. It follows [Writing for the authors](references/author-priorities.md#writing-for-the-authors) and
[Order the work by when it can be done](references/author-priorities.md#order-the-work-by-when-it-can-be-done).
The script reports are working material: their Markdown quotes the passages and groups them by stage, but check
each placement against the paper and the request, rewrite rather than paste, and do not send the authors to a
JSON file or to these reference files.

**Stage and readiness.** Judge the stage from the request and the manuscript: TODO markers, missing sections and
"draft" banners mean work in progress; when unsure, assume work in progress. Open with a few sentences on where
the paper stands and the smallest next steps. For a draft, readiness rests on the current-work groups only; the
end-stage items are not counted and not called blockers unless the authors say they are about to submit.

**The findings, in four groups**, each under its label and current work first:

1. **Fix now**: the science and the evidence. Claims beyond the results (Step 5), numbers that disagree (Step 3),
   wrong or unsupported citations (Step 2), missing methods or comparisons the conclusions need, chat markup or
   a placeholder standing where a citation should be, and hidden text addressed to AI reviewers or a leaked
   secret whenever they are found (Step 7).
2. **Then the writing**: structure, clarity, terminology, claims reworded to match the evidence, text left over
   from a chat interface.
3. **Once you have chosen the journal**: scope and fit, length, required sections, the abstract format, the
   journal's reporting checklist and reference style (Step 4).
4. **Before submission, once the code is final**: archive DOIs and release tags, version numbers quoted in the
   text, the data availability statement and other declarations, the AI-use statement, cover-letter points,
   revision markers and TODO comments, and the upload check (Step 7). Keep this list short for a draft.

Leave out a group with nothing in it. Within a group, put blockers (a confirmed scientific defect, or a verified
submission barrier) first, then major findings, then optional ones with their benefit and effort, and put an item
after the one it depends on ("after the benchmark is rerun, update the numbers in the Abstract"). Group findings
with one root cause and omit irrelevant checks.

**Each finding** is a short paragraph of full sentences: the quoted sentence, table row or line with its section
(the line number, if any, in parentheses), what is wrong and why it matters for the paper, and what to do. Give a
journal rule with what it says, its page as a URL and the date it was read, and keep journal rules apart from
methodological advice and preferences. A source the authors need to open is a full URL (`https://doi.org/...`,
`https://pubmed.ncbi.nlm.nih.gov/<PMID>/`, the journal's page). A number candidate shows its arithmetic. Script
status words (`not_assessed`, `unverified`, `gross`), the scan's check names and the rule IDs in the reference
files never stand alone; describe the problem in plain words, and name the skill behind a merged finding in
parentheses.

**After the groups:**

- **Decisions for the authors**: choices only they can make, a sentence or two each (a narrower claim or more
  evidence, a venue trade-off, how to read an unclear rule). A conflict between the authors' work or request and
  a journal's policy goes here, once, in one sentence naming the conflict and its practical consequence
  ("Bioinformatics asks authors not to have LLMs draft sections; if an editor asks, this would need
  disclosure"). It is never a required fix or a blocker, and it is not repeated elsewhere in the report.
- **What could not be checked**: each material check that could not run, why, and what it leaves open.
- **Corrected, or ready to apply**: corrections a registry or the project's files settle (published version
  of a preprint, a title, a year, a DOI, a miscount), given as one or two sentences of counts by kind and
  whether any changes what a sentence claims; the itemised list is the patch or diff, shown on request. They
  never appear in the groups above or as questions. A reference that meets the criteria of
  [when a reference may be fabricated](../manuscript-reference-check/references/identity-checks.md#when-a-reference-may-be-fabricated)
  is not in this class: it goes under "Fix now" with how serious it is
  (see [what needs no decision](references/author-priorities.md#do-not-ask-about-what-needs-no-decision)).
- **Questions**, only for facts the next step needs that neither the manuscript, the conversation nor the
  project's files answer.

Before handing the report over, run the smell check on it and read it against the pattern list the check
prints (`uv run --script ../manuscript-deslop/scripts/style_profile.py REPORT.md --report --check`, as
[Writing for the authors](references/author-priorities.md#writing-for-the-authors) requires; never a
separately installed `humanizer` skill), and fix what reads as notes or stock phrasing without changing any
fact, quote or number. With the shared record,
update its `checks` and `open_issues` instead of adding a log.

The fixes this skill applies under `edits` go through `manuscript-prose-edit` (its preservation contract and
`guard.py`) for language, `manuscript-journal-adapt` for formatting and AI-use statements and
`manuscript-reference-check` for reference repairs; follow the shared rule on
[revision marks](references/author-priorities.md#scope-iteration-and-review), record each applied edit with
`runs.py change` as the end-of-stage checklist says, and add no per-pass log.

## Files

- Scripts (PEP 723, `uv run --script`, offline unless `--online`; exit codes under Workflow): `scan.py`, the
  mechanical scan; `number_check.py`, ledger, GRIM/GRIMMER, statistics and tables (`references/number-checks.md`);
  `section_roles.py`, detail that may belong in another section (`references/section-roles.md`; 0 whatever it
  lists, with `--before` 1 when an edit added a candidate);
  `hygiene.py`, the package check (`references/submission-package.md`); `precommit.py`, the hook (`--hygiene`
  fails on text hidden for AI reviewers and on a leaked secret; comments stay advisory).
- `references/claim-evidence.md`: claim types, the evidence each needs, inference gaps, design ceilings.
- `references/section-roles.md`: what each section holds and where a detail goes, for IMRaD, methods-last and
  software or resource layouts; the *Misplaced detail* finding; shared by every skill that reviews or edits.
- `references/manuscript-record.md`: the optional shared per-paper record, study-design keys, outcome words.
- `references/venue-requirements.md`: the Step 4 checklist for the chosen venue.
- `references/publisher-policies.md`, `references/venues-and-preprints.md`, `references/target-journals.md`:
  publisher, preprint-server, conference and target-journal policies with their 2026 enforcement notes.
- `references/screening-signals.md`: the tools editors run and every signal with its source; detector reliability.
- `references/journal-policies/`: per-publisher notes with the verbatim AI-policy text, URL, read date and fetch
  route behind each `venues.yaml` entry; `references/policy-snapshots/`: their AI passages as `policy_watch.py`
  last read them, with `index.yaml` (read date, route, failed attempts).
- `references/ai-science-design.md`, `references/notes-factcheck.md`: design review for AI-scientist papers.
- `references/venues.yaml`: machine-readable venue rules, shared with `manuscript-journal-adapt/scripts/venues.py`.
- `references/disclosure-templates.md`, `references/requirement-checkability.md`: AI-use statements per venue
  (`manuscript-journal-adapt` drafts from them); observable requirements versus process claims.
- `references/kobak_2024_style_words.csv`: the 379 excess style words of 2024 (Kobak et al., *Sci Adv* 2025).
