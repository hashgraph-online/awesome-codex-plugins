# Inventory data contract

`scripts/dashboard.py` accepts UTF-8 JSON, schema version 2, which `scripts/collect.py` writes from a
run. Relative evidence paths resolve from the inventory's directory. Evidence files are read
locally; neither manuscript text nor chart data is sent to a service. Only the Python dependency
installation needs network access when uncached.

The input is an adjudicated inventory, not an automatic conversion of every scanner message into an
error. The renderer computes totals from records and rejects duplicate IDs, unknown finding links,
unsupported status values, absent evidence and quotations absent from their source. It cannot establish
semantic support or recognise two different IDs assigned to the same underlying issue; that is the
adjudicator's responsibility ([SKILL.md](../SKILL.md#2-adjudicate-one-record-per-problem)).

## Top-level fields

| Field | Meaning |
|---|---|
| `schema_version` | `2`. |
| `title` | Descriptive title; avoid a claim about measured detection performance. |
| `run_id` | Existing run identifier, or a descriptive identifier for a report without a manifest. |
| `scope` | Versions and review scope, including whether findings are selected or the review is partial. |
| `coverage` | One record per relevant skill: `skill`, `status`, `note`, `evidence`. |
| `findings` | One record per underlying problem; an empty list means no recorded findings within this stated scope. |
| `changes` | One record per distinct proposed or applied edit, independently of finding counts. |
| `limitations` | Plain-language limitations to retain in the dashboard. |
| `illustrative` | Optional Boolean, default false. Set true for synthetic examples; every output labels them. |
| `manuscript` | `title`, `version`, `sha256`, `sections` in manuscript order, for the heat grid, and `path`, the reviewed text relative to the inventory, for the manuscript view. |
| `signals` | raw output screened before adjudication: `skill`, `check`, `count`, `note` (scanner hits by check, referee proposals, reader concerns). |
| `dismissed` | flags examined and rejected: `skill`, `summary`, `why`, and `source` when the stage named what raised it (a script and its check, or `stage`). Counted with dismissed findings, never as problems. A check that passed is no dismissed flag. |
| `not_checked` | checks that could not run: `skill`, `check`, `why`, `leaves_open`. |
| `decisions` | choices only the authors can make, as the adjudication wrote them: `id`, `summary`, `finding_ids`, and optionally `options` with their `option_texts` (two to six alternatives worded for the whole decision, each with its texts; without them, a linked finding's). The dashboard lists these and then every finding with `decision: true` that none of them links; one written decision never hides the stages' own. |
| `panel` | `readers` (`seat`, `takeaway`, `stopped_at`, `next`, `left`, `dips`, `path`, `round`, `isolation`, `model`), the simulated reviewers' `recommendations` (`seat`, `venue`, `recommendation`, `reason`) and `reviewers` (`seat`, `summary`, `strengths`, `isolation`, `model`, and `concerns`: `id`, `severity`, `location`, `concern`, `suggestion`, `route`, `placement`, `cost`, `defence`, `verdict`, `verdict_evidence`, `finding_ids`). |
| `reference` | a review to compare with; [below](#reference-review). |
| `figures` | optional, from `manuscript-figures`; [below](#figures). |
| `story` | optional, from `manuscript-story`: the direction, the story tests and the options only the authors can choose; [below](#story). |
| `coauthors` | optional, from `manuscript-coauthors`: the co-authors' comments on the previous release and how the next one answers each; [below](#co-authors-comments). |
| `argument_map` | optional, from `manuscript-argument-map`: the paper's argument as a graph, with its flags; [below](#argument-map). |
| `todo` | optional, from collect: the authors' to-do marks file beside the manuscript (`STEM.todo.json`) and every mark in it; [below](#to-do). |
| `reference_list` | optional, the manuscript's reference list as the reference check left it (scan.py's JSON in the reference-check folder, else the integrity-check one): one record per entry with `n` (its place in the list), `line`, `text`, `state` (its worst: `fine`, `corrected`, `unverified`, `not-checked`, `wrong` or `retracted`), `link` (doi.org, PubMed or arXiv) and `notes` (what the scanner found, in its words). The Overview shows it as one cell per entry. |
| `venues` | the journal and preprint ladders from manuscript-journal-select, one record per rung: `ladder`, `rung`, `name`, `key`, `chosen`, fit, impact factor, first-decision days, fee, preprint rule, AI-policy points and `ai_policy` (`aspects`: `drafting`, `prompts`, `records`, `detection`, `declaration`, `counted` and `extra`, each with `level` `good`, `warning`, `red` or `unknown` and `text`; `reasons`, `url`, `source`), and for a journal the selection measured the manuscript against, `adaptation` (from `adaptation.json`, written by manuscript-journal-select's `effort.py`): `size` (`no change`, `light`, `moderate` or `major`), `words_to_cut`, `summary`, `measured` (one sentence on what was measured) and `items` (`aspect`, `what`, `have`, `limit`, `change`, `size` `none`, `small`, `medium`, `large` or `unknown`, `source`, `checked`, and for a length or a count `numbers`, the manuscript's figure against the limit and what to do, "211 / 150 · cut 61" or "7,963 / 8,000 · can add 37", with `note` for what qualifies the limit, "advised"). The Journals tab shows the numbers as coloured pills on each chosen journal's card, the other changes as a list, and a table with a row per change and a column per chosen journal. |
| `letters` | each cover letter or presubmission inquiry manuscript-journal-adapt's `letter.py` wrote beside its report (`cover-letter.VENUE.json` and `.md`, `presubmission-inquiry.VENUE.*`): `kind` (`cover` or `inquiry`), `venue`, `journal`, `file`, `text` (the letter as written, its gaps marked `[TO FILL: ...]`), `words`, `passed` (every claim traced, no letter smell), `problems` (what to fix before sending), `gaps` (what only the authors can give), `claims` (the claims file's name) and `written`. The Journals tab shows each letter with its gaps and problems, and the letter itself folded. The gaps reach the To-do list as the stage's own findings (`letter.py` drafts them in the record's `findings`: `major`, `info` for an optional one), not from this field. |

Coverage statuses are `completed`, `partial`, `blocked`, `not_run`, `reused`, `in_progress` (the stage was
still running when the inventory was collected; its evidence quotes its README's title, which does not change
when it finishes) and `unknown`. A completed command is not evidence that its skill covered the whole
manuscript. Coverage needs at least one record, and each finding's `skills` must appear in it. `collect.py`
leaves manuscript-improve out while it is still running (it is the run collecting itself), unless it recorded
findings of its own.

## Findings

Each finding has `id`, `category`, `section`, `summary`, `severity`, `assessment`, `resolution`,
`skills` and `evidence`, and in version 2 optionally `stage`, `quote`, `detail`, `action`, `decision`,
`options` (on a decision only, two to six alternatives, as [stage findings](stage-findings.md#rules) says),
`option_texts` (the passages each option changes, as they stand and as they would read; none in an older run) and
`sources`. A merge keeps the first merged finding's `options` that has some, with their texts. Use the category names of [stage findings](stage-findings.md#rules).

- `severity`: `blocker`, `major`, `minor`, `info` or `unknown`, shown as Blocker, Major, Minor, Optional and
  Could not be checked ([stage findings](stage-findings.md#rules) has the mapping: a referee's `optional` is
  `info`, `uncertain` is `unknown`). Map an existing report's equivalent labels explicitly; do not infer a
  major scientific problem from a style hit.
- `assessment`: `confirmed`, `candidate` or `dismissed`. Confirmed means supported by the recorded
  adjudication in the stated kind of review. It does not upgrade a simulated reader's concern into
  evidence from real readers, or a style preference into a scientific error.
- `resolution`: `open`, `addressed` or `unknown`. Addressed requires a confirmed finding and at least
  one linked applied edit with evidence. Do not mark a proposal addressed.
- `skills`: all reporting skills, with the finding counted once even when several skills found it.
- `stage`: `now`, `writing`, `journal`, `final` or `unknown`, as in the authors' order of work.
- `quote`: the manuscript passage, verbatim; `null` for an absence.
- `sources`: the raw records merged into this one, as `{skill, id}`, so each count can be traced.

## Changes and evidence

A change has `id`, `kind`, `section`, `summary`, `status` (`applied` or `proposed`), `finding_ids`,
`before`, `after`, `anchor`, `why`, `comment`, `evidence` and, for a change to another file than the
manuscript, `document`: that file's name as the run took it in (`paper-supplementary.md`), empty for the
manuscript. The corrected version is built from the manuscript and leaves another file's changes alone;
`collect.py` replays an applied edit on its own file, so a sentence the supplement repeats from the
manuscript is never changed in the wrong copy. `comment` is a question for the authors about the edit, shown
beside it and never written into the text. `why` is the reasoning in one to three sentences: what was wrong
and why the new wording fixes it; the `summary` is only its title. For an applied edit, `collect.py` takes
`why` from the reason recorded with `runs.py change`, whose first sentence becomes the summary. Use null for the before text of an addition or after text of a deletion;
at least one must contain text. An addition names `anchor`, the verbatim passage it follows, so that
the corrected version can place it; a replacement has no anchor. Applied before/after text must occur in its cited evidence files.
An applied edit must be checked against the accepted revision, not inferred from a comparison's
`shown_in_chat` field. Independent prose improvements may have an empty `finding_ids` list.

Every evidence record has `path` and `quote`, both nonempty. The quote must occur verbatim in the
local UTF-8 source. Reference the report's finding and, for an applied edit, the actual retained
before/after comparison or source versions. Use more than one evidence record when needed. The
dashboard embeds excerpts and file names so colleagues can inspect the basis without the local
checkout; `summary.json` also retains source hashes. Full paths and unrelated source contents are not
embedded.

For example, a report that states "One citation names the wrong paper." could support this finding:

```json
{
  "id": "F1",
  "category": "References",
  "section": "Introduction",
  "summary": "A citation names the wrong paper",
  "severity": "unknown",
  "assessment": "confirmed",
  "resolution": "open",
  "skills": ["manuscript-reference-check"],
  "evidence": [{"path": "../manuscript-reference-check/stage-report.md", "quote": "One citation names the wrong paper."}]
}
```

This is a schema illustration, not a real result. Use the actual report's words, location, assessment
and severity, and include its skill in coverage. Add change records only when there is edit evidence.

## Reference review

`reference` compares the run with another review of the same version:

```json
{
  "title": "the referee's review",
  "description": "Robi Tacutu's 39 comments and 26 suggested-edit paragraphs on v0.3, recovered from the revision history.",
  "source": {"path": "reference-items.json", "quote": "a verbatim line of that file"},
  "matched_by": "the coordinating agent, after the inventory was frozen",
  "items": [{"id": "C16", "origin": "reviewer", "kind": "comment", "summary": "...", "category": "Text versus code",
             "section": "3.2", "substantive": true}],
  "matches": [{"reference_id": "C16", "finding_ids": ["IC-4"], "match": "full", "note": "Same percentile method."}]
}
```

`matched_by` (optional) says who matched the items to the run's findings; the dashboard shows it beside the
comparison. Each item is one problem the reference raised, with the same category words. `substantive` is false
for wording-only items. For an item the run did not catch in full, `miss_reason` says why and `owner`
names the skill whose remit covers it, so each miss points at the skill to improve:

| `miss_reason` | Meaning |
|---|---|
| `no-skill-covers` | No skill's remit includes this kind of problem. |
| `skill-did-not-look` | A skill's remit covers it and the run did not examine it. |
| `judged-differently` | The run examined the passage and judged it acceptable, or dismissed the flag. |
| `input-missing` | Catching it needed something the run did not have (a file, a source, the authors' knowledge). |
| `wording-preference` | The reviewer's preferred wording; not a defect in the text. |
| `later-decision` | A change of scope or plan made after this version, not a problem in it. |

`miss_note` gives the specific reason in a sentence. A fully matched item has no miss reason. Each item has at most one match record, listing every finding that answers it;
an item without one counts as not caught. A match never rests on a dismissed flag. The renderer counts
matched, partly matched and not caught items overall, by category and among substantive items, and the
confirmed findings no item matches. Give the reference to collect together with the merge file
(`--merge merges.json --reference reference.json`): the matches name the IDs the adjudication keeps.

## Counting rules

The headline values are confirmed problems, problems to fix now, blockers and major problems,
candidates, applied and proposed edits, and problems several skills found. Dismissed flags, proposed
edits and confirmed problems with unknown resolution stay separate. Status, category, stage and section
charts count confirmed problems by default; the dashboard's filter can show candidates or dismissed
flags instead, never added to them. Change charts count edits only. A finding with three sources is one
finding, and five applied edits linked to one finding are five edits but at most one addressed finding.
The skill chart counts attribution, so its bars add up to more than the total.

Do not sum per-skill attribution as independent discoveries, compare unequal scopes, or label the
fraction addressed as a detector's accuracy. Without a reference, a run cannot show how many problems
the skills missed; with one, the missed count is relative to that reference only.

## Figures

`figures` is optional and comes from `manuscript-figures`' `findings.json`: `limit` (`count`, `counts`, which
is "figures" or "figures and tables", and `source`), `items` (one per figure or table: `id`, `kind` of
`figure` or `table`, `part` of `main` or `supplement`, `caption`, `image` (a figure's), `verdict` of `keep`,
`change`, `merge`, `move-to-supplement` or `move-to-main-text`, `merge_with` (with `merge` only, and then
required: the IDs of the other items it joins into one figure or table), `message`, `why`, `recommendations` each with `kind`
`content` or `visual`, `change` and `why`, `proposed_image`, `code` and `finding_ids`) and `new` (figures to add:
`title`, `kind`, `shows`, `why`, `placement`, `source`, `replaces`, `finding_ids`). `collect.py` makes the image
paths relative to the inventory and follows each finding link to the record kept after merging; the renderer
embeds the images, so the dashboard stays one file, and says when one could not be found or is over 8 MB.
`summary.json` counts the verdicts, the new figures and the main-text display items now and if the authors
accept every move, merge and addition (tables count when the venue counts figures and tables together; a
group of items joined by merges counts once). Which
figures and tables the paper has is the authors' decision: moves, merges and additions are listed as
decisions, never counted as applied.

## Co-authors' comments

`coauthors` is optional and comes from `manuscript-coauthors`' `findings.json`: `round` (the release the
co-authors commented on, such as "0.5"), `next_round` (the release that answers them, or null while it is
not written), `source` (the ledger's file name, never a path) and `items`, one per comment or suggested edit,
in the ledger's order: `id` (unique; `C<n>` for a comment, `S<n>` for a suggestion), `kind` of `comment` or
`suggestion`, `author`, `date`, `where` (the manuscript heading), `anchor` (the text the comment is attached
to in the Doc), `comment` (verbatim), `replies` (each `author`, `date`, `text`), `edits` (a suggestion's
own: `deleted`, `inserted`), `resolved` (true, false, or null when the export does not say), `status` of
`addressed`, `partly`, `open`, `declined` or `not-on-point`, `change` of `changed`, `unchanged`, `removed`,
`moved` (no counterpart in place, but a revision-mark segment named for the comment holds it
elsewhere; its text is `after`), `not-located` or null, `before` and `after` (the paragraph in each release, or null), `now` (the verbatim
passage of the new release that answers it), `why` (what was done and why, or why not), `next` (what could
still be done), `rev_ids` (the revision-mark segments of the new release that hold the answer) and
`finding_ids` (the `CA-n` findings for a comment not fully answered). The renderer rejects two items with
one ID, a `declined` or `not-on-point` item without `why`, an `open` or `partly` one without `next`, an
`addressed` or `partly` one without `now`, edits on a comment, and a link to a finding the inventory does
not have. `collect.py` takes the object from the stage's newest `findings.json`, keeps the ledger's name
only and follows each finding link to the record kept after merging (a dismissed one is dropped).
`summary.json` counts the items by status and by co-author and how many are answered: addressed, or
declined or set aside with the reason given. The Co-authors' comments tab (`#coauthors/C40` opens one) shows
each comment with its thread, the before-and-after word diff, the reason and what could still be done, and
links to its findings and to the passage's edit history in the manuscript.

When the comments were matched against the run that produced the release (`comments.py gaps`), the object
also carries `gap_run` (that run's ID) and `gap_matched_by` (who matched them), and each matched item a `gap`:
`verdict` of `caught` (one of the run's problems names the same thing, whatever became of it), `partly` (names
part of it), `missed` (none does) or `introduced` (the passage was written by the run's own applied edits),
`finding_ids` (the run's problems; required for caught and partly), `change_ids` (the applied edits; required for
introduced), `miss_reason` on the reference review's scale (none when caught), `owner` (the skill whose remit
covers it) and `note`. An item with no `gap` was not judged; one not on point needs none. When `gap_run` is this
inventory's `run_id`, the renderer rejects a gap that links a finding it does not have or a dismissed one, or an
edit that was not applied; matched against another run (the next run's dashboard showing the comments on the
release an earlier run produced), the links name that run's records and are shown without checking or linking.
`summary.json`'s `coauthors.gap` counts the judged items by verdict, the misses by reason and by owner (leaving
out wording preferences, later decisions and what needed the authors' knowledge), the items not judged, and the
same for each co-author (`by_author`: `judged`, a count per verdict and `by_owner`). The tab opens with "Did the
run that produced vX.Y catch them?", with a bar and a row per co-author, marks each comment with its verdict and
filters by it; the changes workbook adds a column "Did the run catch it".

## Argument map

`argument_map` is optional and comes from `argument-map.json`, which manuscript-argument-map's `argmap.py findings`
writes beside its `findings.json`: `paper` (the file's name), `nodes` (`id`, `kind` of `claim`, `evidence`,
`citation`, `assumption` or `caveat`, `root`, `quote` word for word from the paper, and where the map gives them
`type`, `strength`, `section`, `text`, `shown_in`, `design`, `system`), `links` (`source`, `target`, `type` of
`supports`, `attacks` or `qualifies`, `warrant`, `answered_by`), `flags` (`kind`, `nodes`, `node` the one its finding
quotes, `why`, `severity`, `finding_ids`, and `graph_only`, why a second reading kept it on the graph with no finding) and `shape` (`roots` with each root's `id`, `depth` and `evidence`,
`median_depth`, `max_depth`). Every link and flag names a node of the map. `collect.py` follows each flag's finding to
the record kept after merging and drops one that was dismissed. Before that, an `AM` finding whose quote is the
passage another stage's finding quotes (eight words in a row, or the whole of a shorter quote of five or more) is
folded into that finding: its skill and source join, its point is added to the detail, and the kept finding's
severity and wording stay; its flag then opens the kept finding. The Argument map tab, shown only when a run has a
map, draws it with the page's own code (no network): root claims at the top, the claims that carry them below,
evidence at the bottom, shapes and colours by kind, attacks red, qualifiers dashed, flagged nodes ringed, each node shown by its own words and
named by its kind, never by its id; a level of more than twelve nodes folds the evidence under each claim behind a count the reader unfolds. Evidence sits one level
under the claim it carries, and each level's order is the one with the fewest crossings found by sweeping the
neighbours' mean places up and down. A map of more than 40 nodes with several roots opens on the root with the
largest part; a bar of buttons shows another root's part or the whole map, and opening a node of another part moves
there. Each node sits one level under the lowest node it links to, so links run down the page. Only the node a flag is
about is ringed. With a node open, its own links are drawn thick and the rest faint. The view opens on the selected
node, else on the root claims. A node opens its quote,
links and flags, each flag links to its finding, and a finding's detail links back to its node (`#argmap/C3`).

## Story

`story` is optional and comes from `manuscript-story`'s `findings.json`: `direction`, `confirmed` (the authors
confirmed it), `drift`, `tests` (each with `test`, `result` of `holds`, `partly`, `fails` or `not-run`, `note`,
`finding_ids` and `change_ids`) and `options` (each with `title`, `summary`, `readers`, `cost` and `option_texts`, the title and
opening as they stand and would read). The Story
tab shows it with the story stage's findings and edits; without it the tab shows those alone.

## To-do

`todo` is what collect found of the marks the authors made in the dashboard's To-do tab: `file` (the file's name,
never its folder; the name the tab saves under while there are no marks yet), `schema_version` (`1`), `manuscript`
(the manuscript's file name) and `marks`. The file beside the manuscript holds the same fields but `file`, and the
marks of every run of the paper, the oldest first. The To-do tab writes it, and so does the Decisions pane in
Claude Code (`hooks/progress`), for decisions only, in the same shape, and `todo.py merge` when it brings in
another copy's later marks (the previous round's, in a project kept in rounds). Each mark is on one item of one
run, at most once:

| Field | Meaning |
|---|---|
| `run_id`, `kind`, `id` | The item: its run, its kind (`decision`, `question` for an applied edit that asks the authors something, `proposal`, `problem`) and its ID in that run. |
| `mark` | `approved`: do it, or keep the edit. `redundant`: drop it, undo the edit, and do not raise it again. |
| `reason`, `marked_at` | The authors' reason or answer (optional) and when they marked it (ISO 8601); of two marks on one item, the later wins. |
| `summary`, `section`, `category`, `quote`, `action`, `before`, `after`, `anchor`, `finding_ids` | What the item said, so a later run whose IDs are its own recognises it. |

A decision's item carries `options`, the decision's own or else those of the first linked finding that has some,
which the tab lists numbered as the Decisions pane numbers its buttons, and the Word review and the Google Doc
comments say as "Options: (1) ...; (2) ...". `option_texts` of the same record come with them, and each place shows
them under their option. A decision with no mark of its own takes the mark made before the dashboard stage on a stage's
decision it links or that was merged into one it links (`dashboard.own_mark`), unless two such marks disagree.
The tab's items are computed, never stored (`dashboard.todo_items`): the decisions, the applied edits that ask a
question, the proposals in this version or waiting for an answer (a held proposal is not one) and the open blocker
or major problems none of those and no edit in the text answers. An item restates a mark when it says word for word
what the marked item said (`dashboard.restates`): an edit with the same text before and after, a decision with the
same summary, a problem about the same passage with the same category or summary, or about no passage with the
same summary; spacing, case and a final full stop aside. An item restating an earlier run's redundant mark, with no
mark of its own run, is set aside; `summary.json`'s `todo` counts the items, the open, approved and redundant ones,
the set-aside ones and the items by kind.

## The manuscript card

`runs.py handover RUN` also writes `<manuscript stem>.card.json` beside the manuscript, replaced at every
handover: what a page listing every project's manuscripts needs, without the run folder being committed. A
reader refuses a `schema_version` it does not know.

- `schema_version` (1), `kind` ("manuscript-skills card"), `manuscript` (the file name, beside the card), `title`
  (the title given to collect, else the manuscript's own);
- `google_doc`: `{round, url}` of the latest co-author round's Doc of this manuscript, or null; `rounds.py
  record` and `push` refresh it when they record a new link;
- `run` (the run folder, relative to the card), `plugin` (its version), `updated_at`;
- `dashboard`, `corrected`: the handed-over file names, or null;
- `counts`: `open`, `open_rule` (how `open` was counted: after the newest re-check, as the dashboard counts, a
  problem it found fixed is not open), `by_severity`, `by_category`, `decisions_open` (the run's decisions and
  decision findings not yet marked in the To-do tab);
- `findings`: each open problem of the adjudicated inventory (not dismissed, not addressed, not found fixed) as `{id, category,
  section, severity, summary, decision}`.
