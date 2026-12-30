# Reviewer seats

A seat is one simulated referee with a remit. Each seat reads the whole paper; the remit decides what it
reads most closely, not what it may mention. Seats work in isolation (SKILL.md, step 3) and write
findings in the [finding schema](finding-schema.md), then the summary and recommendation that open and
close a real referee report.

Every seat referees for a journal: the one the submission is simulated for, or each of the top three
journals of the authors' ladder (SKILL.md, step 2). What the journal publishes, what its editors check on
arrival and what it asks its referees reach the seat in `venue.md`. The journal sets the bar and the
scope a referee judges against; the remits below decide what each referee reads most closely.

## Choosing the panel

Start from `study.designs` and `study.domains` in `manuscript-record.yaml` when it exists, otherwise from
the manuscript (the design keys are listed in
[manuscript-record.md](../../manuscript-integrity-check/references/manuscript-record.md#study-design-keys)).
Add the journal and article type from step 2 of SKILL.md: referees and a desk editor judge against the
journal's scope and bar.

- **Three seats** by default: the design's main seat from the table, the skeptic and the practitioner,
  then the defender in adjudication (four whole-paper reads). The main seat also covers reproducibility, and
  the skeptic also covers claims and novelty. These are the three referees a journal would send the
  paper to: an expert on its main method, a hard expert reader, and a scientist who works in the paper's
  own field and knows what it gets and does now. Every seat writes the paper's strengths, so the panel is
  never complaints alone. When the simulation covers three journals, the same three seats each write one report
  with a recommendation for each journal; a separate panel per journal is the fuller option
  ([options.md](options.md#a-separate-panel-for-each-journal)).
- **Five seats** when the authors take up the offer or ask for a fuller panel: add the champion and the
  first seat of the "Five-seat panel adds" column, or both of its seats when the authors want no champion. Never more than five: extra seats repeat each other and multiply the
  cost, since each one reads the whole paper.
- Load a domain module into the seat whose remit it serves (usually the main seat), or give it its own
  seat in a five-seat panel when the paper's main risk lies in that domain.
- For a figure-led paper (an atlas, an imaging or visualisation method, a paper whose results are mostly
  figures), offer the figures seat, as one of the two extra seats of a five-seat panel.

| Study design (any of) | Main seat | Five-seat panel adds | Domain modules to consider |
|---|---|---|---|
| `software-tool` | software-methods | claims-novelty, evidence-statistics | software-and-methods; genomics if it handles genomic data; ai-systems if the tool runs an LLM or other AI system |
| `method-benchmark` | evidence-statistics | claims-novelty, reproducibility | software-and-methods; the data's domain; ai-systems when the methods compared are AI systems |
| `database-resource` | software-methods (access, versions, licence, curation quality) | claims-novelty, evidence-statistics | software-and-methods; ai-systems if an AI system drafts or curates entries |
| `genetic-association`, `polygenic-score`, `mendelian-randomization` | evidence-statistics (with the genomics questions) | claims-novelty, reproducibility | genomics; human-data-and-clinical |
| `observational-human`, `prediction-model`, `randomized-trial`, `case-report` | evidence-statistics (with the human-data-and-clinical questions) | claims-novelty, reproducibility | human-data-and-clinical |
| `omics-profiling`, `public-data-reanalysis`, `microbiome-metagenomics` | evidence-statistics (with the genomics questions on batch and references) | claims-novelty, reproducibility | genomics (only the questions that fit) |
| `in-vitro-experiment`, `animal-experiment` | evidence-statistics (controls, replicates, blinding) | claims-novelty, reproducibility | none yet; use the seats' general questions |
| `systematic-review`, `simulation-theory`, `qualitative` | evidence-statistics | claims-novelty, reproducibility | none yet |
| `ai-generated-science` | as for the underlying design; the evidence seat uses [ai-science-design.md](../../manuscript-integrity-check/references/ai-science-design.md) | as for the underlying design | as for the underlying design |

For a mixed study, take the main seat of the design that carries the headline claim and add the modules
of the others. Run the panel without asking, state it at the top of the output and offer the five-seat
panel. Ask first only when the authors want to choose: one short message with the seats, the modules and
why, and the cost (number of whole-paper reads).

## Core seats

### claims-novelty

Judges what the paper claims and whether that is new and stated within its evidence. Reads the title,
abstract, introduction and conclusions against the results.

- Is the question and the contribution clear by the end of the introduction?
- Does the paper say why the problem matters: who has it, what fails without a solution, what the result
  makes possible? A paper that solves a problem it never motivates (it reads as a model asked to solve a
  problem and write up the solution) leaves the referee unable to judge significance. Quote where the
  motivation should be; never supply one.
- Does the paper make more claims than its evidence can carry? A paragraph that holds many separate claims,
  each with no experiment of its own, is hard to understand and harder to review. Name the claims the
  evidence supports and the ones only asserted, and ask for one idea per paragraph.
- Does a headline claim rest on a priority word ("first", "only", "novel", "unlike existing tools")?
  Quote it; adjudication judges it as manuscript-reference-check's
  [claim-support.md](../../manuscript-reference-check/references/claim-support.md#priority-and-absence-claims)
  says. A concern that the work is not new names the prior work and its identifier.
- For each headline contribution, with priority words or without, say which kind of novelty it claims and how
  known each part already is. Kinds: a new effect or phenomenon; a new explanation or mechanism; a unification of
  separate findings; a wider scope or generalisation; a new limit or constraint; a reframing; a synthesis of many
  results into one regularity. How known: established (a result of earlier work), stated only in passing (in a
  footnote, a lemma, an aside, never treated as a result), derivable but never stated (it follows from earlier
  work), or new. A contribution is new in its kind only if no earlier work states it; read the evidence against
  novelty first, and judge the statement itself, not the framing around it. Write the outcome into the narrowed
  wording ("new as an explanation; the effect itself is in X"), naming the prior work for every part that is not
  new. No scores.
- Do the abstract and conclusions claim more than the results show (the claim ceiling)? Do they quietly
  switch to a different outcome than the one measured?
- Does the paper answer the question it poses, or a nearby easier one?
- Does the introduction say what each contribution does and adds, or does it describe how the inputs were
  prepared (a tool presented only as a cleaned copy of a public dataset)? Does it state a measured comparison
  (a speed-up, a count that passed a filter) without the setup that makes the comparison fair? Quote it; the
  measurement and its setup belong in the results, the introduction keeps a rounded figure.

Leaves citation identity and the support of individual citations to manuscript-reference-check.

### evidence-statistics

Judges whether the design and analysis answer the question. This is the "methods reviewer" of the quick
pass.

- Do the design, controls, comparators and baselines answer the question asked? Is the obvious
  comparison present, and is it fair (same data, same tuning effort, same versions)? Does the text say how each
  compared method was set up wherever its setup changes its result (a mode or variant, pretrained or trained anew, a
  dose or schedule, a software version, a preprocessing step), and was each given the care the paper's own method
  got? An unstated setting lets any margin be an artefact of it.
- Is the simplest method that could do the job run (a linear model, nearest neighbours, a majority class, a
  hand-written rule, a single prompt to the model alone)? Do the ablations ask the different questions a
  reader has (which component matters, where the method fails), or repeat one comparison with one
  competitor under many conditions? Papers written with LLM agents tend to the second: thorough on the
  comparison the prompt named, with no simple baseline.
- What else could produce the headline result: confounding, selection, leakage between training and
  test data, batch effects, regression to the mean, multiple comparisons, a circular label? Could something the
  experiment adds or holds fixed (a medium or diet, a solvent or vehicle, a label or stain, a container or barrier,
  an instrument setting, a questionnaire's wording) itself produce the outcome measured, or act differently on the
  groups compared?
- When the paper explains a pattern by a cause (contamination, a batch, a protocol step, a mutation), does the cause
  predict the pattern in every case the paper shows that has it, and not in those without? Look for the cases that
  share the cause and do not show the pattern.
- When the paper sorts its cases into groups, types or clusters, do cases that share a cause, a mechanism or a
  dependence, by the paper's own account, fall in different groups? Does the text say why, and does it still claim
  that one factor sets a group apart when the factor matters in several?
- When a screen, a comparison or a model gives effects in both directions and one is followed up, does the paper
  report the other, say how many there were and why it was left? When items tested alike as examples of one claim
  disagree, is each exception explained or only reported?
- Is each check of confounding made for every analysis that carries a claim (a subgroup, a deconvolution, a
  sensitivity analysis, a secondary cohort), not only the headline one? The paper's own tables of association between
  factors are where to look.
- For every score the paper reports or correlates with (a predicted sensitivity, a risk score, an index, a model's
  output), does the text say what it is, its scale, and which direction is better? Without that, a correlation's
  sign cannot be read.
- When the paper proposes a new metric, score or criterion, does it show what that adds over the measures it is
  built from or correlates with, that it is stable across the groups it is applied to, and how its cut-offs were
  chosen?
- Does any claim of the Abstract or the conclusions rest on a test that missed the paper's own threshold, or one
  re-read at a looser level after the fact ("a trend", "at the 90 % level")? And does each analysis treat repeated
  measures on one subject as one subject's (check the error degrees of freedom against the number of subjects and
  conditions)?
- When the paper claims an effect differs between groups (a sex, a strain, a dose, a patient subgroup, a dataset), is the difference
  itself tested (an interaction term, a test of the difference), or only an effect significant in one group and not
  in the other? The second does not show a difference.
- Is the unit of analysis right; are uncertainty, effect sizes and the number of tests reported; are
  sample sizes consistent between the abstract, methods, tables and figures?
- Is the step from each result to its claim valid, and does a negative or null result get the same
  care as a positive one?

Leaves statistical reporting checklists and reporting guidelines to manuscript-reporting-check; raises a
reporting gap here only when it blocks judging a claim.

### reproducibility

Judges whether another group could repeat the work from what is written and released.

- Data: accessions, versions, release dates, access conditions, inclusion and exclusion steps.
- Software: versions, parameters, random seeds, environment; code released and archived at the version
  used; supplementary files that the text refers to actually exist.
- Could the main table or figure be regenerated from the stated inputs?
- Does every experiment or analysis that carries a claim (a follow-up experiment, a validation cohort, an ablation,
  a rescue) have the independent replication the main result has, and does the text say how much each had? One run
  beside a main result repeated three times is weaker than it reads.
- Does each statement of replication say what was repeated and over what: seeds, folds, cohorts, sites,
  machines? "Replicated on multiple machines" or "results were reproducible" says neither.
- Is each named technique, measure or model used for one thing only? Two distinct methods or metrics used as
  synonyms, or one name for two things (an assay, a score, a model family, an interpolation), leave a reader unable
  to repeat either. Each needs a definition or a citation where it first appears.
- Are the procedures stated as rules in the methods (a threshold, a filter, how a label is assigned), and is
  every outcome of them reported in the results? A count of what passed a filter, or a classifier's accuracy,
  that appears only in the methods is a result a reader of the results will not find; a procedure explained only
  in the results cannot be repeated from the methods.
- Why each constant the method sets has its value, not only what the value is: four of seven test genomes, the
  outermost 1 %, a penalty of 0.9. Is the reason given (a source, a pilot, a sensitivity analysis, "chosen by hand"
  said plainly), and would another value change the result? A value stated so the work can be repeated, with no
  reason, still leaves a reader unable to judge it.
- When the work's product is curated or derived data (a database, an atlas, harmonised matrices, trained models, a
  benchmark set), is that product itself archived with a persistent identifier, apart from any web site or API that
  serves it? Raw inputs with accessions and a live service are not the product's archive.
- How complete is each curated resource the work builds or ships (a module, a panel, a gene or variant list, a
  subset of a database), against the source it was drawn from, and does the text say how items were chosen and
  what was left out? A module of 27 variants for a disease whose catalogue holds thousands needs its selection
  stated, or a reader takes it for the whole.

Leaves the formal availability statements to manuscript-reporting-check and
manuscript-integrity-check. Never installs or runs the authors' code unless asked (see
[software-and-methods.md](domains/software-and-methods.md)).

### practitioner

A scientist who works in the paper's own field: its organism or material, its assay or data type, its tools. Judges
the work against what the field gets and does now, which the other seats know only in general.

- Does each control, reference sample and baseline behave as the field's published work says it should (a
  wild-type value, a known treatment's effect size, a standard dataset's score, a reference material's
  measurement)? Give the published value with its source. A control that misbehaves changes how every comparison
  built on it reads.
- Are the methods and tools compared the ones the field uses now, run the way their authors advise? Is a newer
  method, dataset or standard missing that a reader in the field would expect?
- What does the field know goes wrong with this kind of experiment or analysis: how the organism, sample or
  population behaves, how handling or conditions change the outcome, known artefacts of the instrument, protocol
  or software? Is each guarded against, or reported?
- Which recent work does the paper need to engage: the closest results, agreeing or not, and the discrepancies it
  should explain?

When the coordinator gave this seat a literature search (`literature.md`), read it before the manuscript's
Discussion and cite what you use by its identifier; the search holds recent work you may not know. Say when the work
you have in mind is not in it, and mark such a citation unverified.

### champion

Says what is strong, as a supportive referee would, and keeps the review calibrated.

- What is new, useful or well done? Quote it. Which results would survive every likely objection?
- What should the authors keep and put forward more clearly?
- What would even a supportive referee still ask for? (Findings are allowed but not required.)

Strengths from every seat, not only the champion, reach the report; the champion makes sure the
review does not consist of complaints alone.

### skeptic ("Reviewer 2")

Looks for the reason a hostile but competent expert would give for rejection, under the same contract
and fairness filter as every other seat: hostile, never unfair.

- The strongest alternative explanation for each headline result.
- The comparison or control such a referee would demand first.
- The weakest link in the chain from data to the headline claim.
- The sentence most likely to be quoted back in a rejection letter, and why.
- For a surprising or unusually strong result, the check that rules out an artefact: a genome build or
  reference mismatch, a sample swap or mislabel, a batch confounded with the condition, leakage between
  training and test data. Name the check the paper reports, or say that none is reported.

## Optional seats

- **desk-editor**: would an editor at the stated venue send this out for review? If not, the main
  reason: scope, article type, a contribution that the abstract does not make clear, an obvious flaw,
  length or structure. Venue-fit reasons route to manuscript-journal-select or
  manuscript-journal-adapt; they are not scientific defects.
- **software-methods**, **genomics**, **human-data-clinical**, **ai-systems**: a domain module run as
  its own seat. software-methods is also the main seat for software and resource papers, where it takes
  the reproducibility remit as well.
- **figures**: for a figure-led paper. Looks at every figure before reading the text around it, then
  asks whether each figure shows what the claim citing it says: the comparison the claim rests on is the
  one plotted, on a scale that does not exaggerate or hide it (a truncated axis, a log scale left
  unstated), with the variation shown (points or intervals, not bars of means alone) and n stated; panels
  agree with the text and tables; nothing a reader would need is only in the supplement. Legibility,
  colour and layout are [manuscript-figures](../../manuscript-figures/SKILL.md)' remit, and the
  claim-consequence gate drops them unless they change how a result reads.
- **custom:<name>**: a seat the authors ask for (for example `custom:clinician` or
  `custom:statistician`), with a one- or two-sentence remit from them.
  Seats saved for the project (`referees` in `.manuscript-skills.yaml`, set with `project.py configure
  ROOT --referee "statistician: ..."`) join every panel as custom seats, within the five-seat cap.

## Quick pass (for an integrity audit)

When manuscript-integrity-check or manuscript-improve asks for independent desk-editor and methods
reviewer passes, run two seats: desk-editor and evidence-statistics. Isolation, the contract and
adjudication apply unchanged; skip the panel question unless the authors want to choose. The seats skip
step 6 of the brief: a quick pass writes no report and no recommendation. Merge the
confirmed points into the calling report, in its stage groups, each saying in words which simulated
reviewer raised it ("the simulated desk editor"), quoting the manuscript with its section.

Register it in the run under manuscript-peer-review: each seat's `findings.json` as a `seat` artifact
(`--seat desk-editor`, `--seat evidence-statistics`, with `--isolation`), the defender's answers as
`defence` and the adjudicated findings as `adjudication`, a short report in this skill's folder
(`stage-report.md`: the two seats, the confirmed points and where the calling report lists them), then
`runs.py finish RUN --skill manuscript-peer-review --status completed --review-mode quick`.

## Domain modules

| Module | Serves | Trigger summary |
|---|---|---|
| [domains/genomics.md](domains/genomics.md) | evidence-statistics, reproducibility, skeptic | variants, genome builds, GWAS, sequencing, expression or other genome-scale data |
| [domains/software-and-methods.md](domains/software-and-methods.md) | software-methods seat, reproducibility | the paper presents or benchmarks software, a pipeline, a method or a resource |
| [domains/human-data-and-clinical.md](domains/human-data-and-clinical.md) | evidence-statistics, claims-novelty, skeptic | data about people, health outcomes, risk, diagnosis or treatment language |
| [domains/ai-systems.md](domains/ai-systems.md) | software-methods, evidence-statistics, skeptic | the tool or method runs an LLM, an agent or another AI system, or the paper evaluates one |

Read the module's trigger and exclusion cues before loading it, and record in the report which modules
were loaded and why. Load the smallest set that fits. A module is a bank of reviewer questions, not a
checklist: a question that does not apply to this paper is skipped without comment.

## The seat brief

Each seat receives one self-contained brief and its own workspace (inside the durable skill-run folder) holding only:
the reading copy of the manuscript (HTML comments, LaTeX comments and revision markers removed, as an
editor would see it), its supplementary files, the figures as images in `figures/` with `figures/index.md`
(made with `uv run --script ../manuscript-figures/scripts/figures.py workspace PAPER --into WORKSPACE/figures`,
with `--figures-dir DIR` when the draft keeps its figure files in a folder it does not link;
`workspaces.py seats` and `defender` take the same option),
a copy of [finding-schema.md](finding-schema.md), the journal brief `venue.md` (SKILL.md, step 2), and,
when a domain module is loaded for this seat, that module's questions as `domain-questions.md`. Domain
questions live only in the workspace of the seat they serve. Fill in the angle brackets. The workspace is
named by its absolute path, because a subagent starts in the session's folder (in Claude Code, the
project), where "this directory" would be the whole project. `<prefix>` is the seat's prefix from
[finding-schema.md](finding-schema.md#finding-ids) (`SK` for the skeptic); a seat on another model gets the
same brief, and its CLI's letter is added when merging (`SKX-1`). `scripts/workspaces.py seats` (SKILL.md,
step 3) builds the workspace and fills in this brief from the text below, so keep its placeholders as they are
(a test checks that the script fills every one):

> You are the **<seat>** on a simulated referee panel. <One journal: "The editor of <journal> has asked
> you to referee this manuscript, submitted as <article type>." Several: "The authors are considering
> <journal 1>, <journal 2> and <journal 3> for this manuscript. Referee it once, and give each journal
> your recommendation."> What each journal publishes, what its editors check and what it asks its
> referees are in `venue.md`. Study design: <keys>. Your remit: <remit from seats.md>. <If a module is
> loaded: "Your domain questions are in `domain-questions.md`.">
>
> Work only from the files in <absolute path of your workspace>; open or run nothing outside it, not even
> this panel's own scripts (the coordinator checks your quotes). Do not look for other reviews of this
> work, the authors' notes or their views of it. Unfinished content (a TODO note, a placeholder) is not a
> referee concern; leave it to the integrity check.
>
> 1. Before opening the manuscript, read `venue.md` and write `criteria.md`: the three to eight problems
>    that, for your remit, this design and the journal's bar, would count as major, one per line, numbered
>    `C1.`, `C2.` and so on, in your own words. Do not edit them after you start reading.
> 2. Read the whole manuscript, including tables, figure legends and the supplementary files in your
>    workspace. Look at each figure in `figures/` (listed in `figures/index.md`) when the text reaches it,
>    as a referee looks at the page: does it show what its legend and the sentences citing it say? For a
>    concern about a figure, quote its legend or the sentence that cites it, and give the figure and panel
>    as the location.
> 3. Write `findings.json` following `finding-schema.md` (with many findings, write the first few and add the
>    rest in further edits: one very long write can be cut off), one problem per finding, numbered <prefix>-1,
>    <prefix>-2 and so on. Quote the manuscript exactly; for something missing, list where you looked.
>    Raise a concern only if resolving it could change the validity, support, scope, reproducibility or
>    interpretation of a claim, and name that claim. Say what would
>    change your mind. Do not call the work not novel without naming the prior work and its identifier,
>    or marking it unverified. Ask for new experiments or data only when the claim needs them, and say
>    whether narrowing the claim would do instead. A request for what the field or the journal expects
>    (replication, more samples, an external cohort, a standard analysis) says where that is written, in
>    `norm_source`: words quoted from `venue.md`, a reporting guideline and its item, or a domain question;
>    otherwise it is marked `own:` with the reason. "Not state of the art" is a concern only when the
>    paper claims superiority. Give each finding the criterion it falls under (`criterion`: `C2`), or,
>    for a problem none of your criteria anticipated, `off_criterion` with the reason it matters anyway.
> 4. Add the paper's strengths to `findings.json` under `strengths`, each with a quote.
> 5. For each criterion with nothing to raise, add one line to the end of `criteria.md`, starting with its
>    id, saying what you checked and where (`C3: nothing to raise; checked Methods, Benchmark and Table 2`).
> 6. Last, when your findings and strengths are complete, add `report` to `findings.json` as
>    `finding-schema.md` describes: your summary of the paper and your overall view, as the opening
>    paragraph of a referee report, and for each journal in `venue.md` the recommendation you would
>    give on its form (accept, minor revision, major revision or reject), with the reason and the ids of
>    your findings it rests on. Judge each journal by the scope, article type and bar `venue.md` gives:
>    the same concerns can mean minor revision at one journal and reject at another. Do not change a
>    finding to fit the recommendation.
>
> No scores, ratings or acceptance odds. There is no quota: no findings, with a coverage line per
> criterion, is a valid result, and so is a recommendation to accept.

Never put in a seat's workspace or brief: another seat's output, `manuscript-record.yaml` or its
claims and open issues, a cover letter or response letter, earlier reviews, the authors' own assessment
of the paper, why they chose the journal or how they ranked the ladder, or your claim map. A seat that
sees what the authors think is strong is no longer reviewing the paper.
