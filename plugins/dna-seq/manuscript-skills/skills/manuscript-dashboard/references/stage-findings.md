# Stage findings: the file every skill writes for the dashboard

Besides its report for the authors (`stage-report.md`; `report.md` in older runs), each finding-producing skill in a run writes
`findings.json` in its own run folder, `RUN/<skill>/findings.json`, even when it found nothing (an empty
`findings` list with what it covered, and `not_checked` for what it could not). `runs.py validate --final`
refuses a finished stage without it. `scripts/collect.py` merges these into one inventory, so a
problem two skills found is counted once and nothing a skill recorded is dropped. The report stays the
authors' document; this file is the same findings in a form a script can count. Six skills write none:
manuscript-dashboard (it reads them), manuscript-improve (its findings are the dashboard's adjudicated
inventory, save the outside reader's on the passages the run wrote, which `comprehension.py check --findings`
writes to `RUN/manuscript-improve/findings.json` for collect to read), manuscript-other-models (its seats report into the panel that ran them, whose `not_checked` lists
a seat that failed) manuscript-mark-people (it writes a people list) and manuscript-write (it writes a claim plan, before
there is a draft to review) and manuscript-retro (it judges a run of the plugin, not the paper).

```json
{
  "skill": "manuscript-integrity-check",
  "findings": [
    {
      "id": "IC-1",
      "category": "Numbers and statistics",
      "section": "5.1 Annotation Speed",
      "quote": "verbatim passage from the manuscript, at least three words, or null for an absence",
      "looked_in": ["only for an absence: where you searched"],
      "summary": "the problem in at most fifteen words",
      "detail": "what is wrong and why it matters for the paper, one to three sentences",
      "action": "the smallest change that fixes it",
      "severity": "blocker | major | minor | info | unknown",
      "stage": "now | writing | journal | final",
      "confidence": "confirmed | candidate",
      "decision": false,
      "options": ["only on a decision: each alternative the authors choose between, as an instruction that stands alone"],
      "option_texts": [
        {"option": 1, "section": "Abstract", "before": "the passage as it stands, verbatim and whole", "unchanged": true},
        {"option": 2, "section": "Abstract", "before": "the same passage", "after": "the passage as it would read, whole"}],
      "evidence": [{"path": "stage-report.md", "quote": "a verbatim sentence from that file that states this finding"}]
    }
  ],
  "changes": [],
    "dismissed": [{"summary": "a flag you looked at and rejected", "why": "the reason",
                 "source": "what raised it: the script and its check (scan.py undated), or stage for your own doubt",
                 "claims": ["CC4"]}],
  "not_checked": [{"check": "what could not run", "why": "the reason", "leaves_open": "what stays unknown"}]
}
```

A `dismissed` entry is a flag that was raised and did not hold: name what raised it in `source`, so a script's false
alarm reads apart from a doubt the stage cleared. A check that passed (values recomputed and consistent, a figure's
numbers matching the text) is no dismissed flag: say it in the stage report's account of what was checked.

`runs.py finish` checks the stage's newest `findings.json` against these rules with
`scripts/stage_check.py` and refuses to finish until it meets them, naming each record and field: the shape
collect needs (a change's `kind` and its evidence as a list of `{path, quote}`), the prefix, each evidence
quote in its file, each finding's `quote` in the manuscript (a revision mark inside it is named), and each
proposal's before-text once in its file. Run it yourself before finishing:
`uv run --script ../manuscript-dashboard/scripts/stage_check.py RUN --skill SKILL`. For the quotations in a report's own
prose, `stage_check.py quotes REPORT.md --run RUN [--source FILE]` lists each one no source holds. Fix a refused record in
the next attempt (`findings.2.json`), never in a registered file.

Write each finding once: `uv run --script ../manuscript-dashboard/scripts/stage_findings.py ITEMS.yaml --run RUN
--skill SKILL --paper PAPER.md [--head HEAD.md] [--tail TAIL.md]` writes the report's list of findings (by stage,
another check's points apart, what was set aside and not checked) and `findings.json` from one items file, each
record's evidence the report's line that states it. Before it writes anything it runs `stage_check.py`'s refusals on
the drafted records and report, the ones `runs.py finish` would raise (a quote the manuscript lacks or of fewer than
three words, a finding handed to this stage with no answer, a comprehension finding below minor, ...), and names each;
never write a generator of your own for this. Build the items file one finding at a time with `stage_findings.py add
ITEMS.yaml --skill SKILL --paper PAPER.md --id ... --summary ... --detail ... --action ... --quote ... --severity ...
--stage ...` (`--looked-in` for an absence, `--decision --option ... --option-texts FILE`, `--merge`, `--owner`, `--category`,
`--section`): each finding is checked as it is added and refused on the spot, so a long list is many short commands.
Several items files written whole (`items-1.yaml items-2.yaml ...`, read in order) work too; `stage_findings.py
check` with the same arguments runs every refusal on them (proposals, dismissed and unchecked items included) and
writes nothing, so a file written whole is checked as often as needed before the one write. The report's other prose goes in the head
and the tail. A finding about a supplement quotes the supplement: the run's text inputs are all quotable (`add` reads
them with `--run RUN`, or name the file with `--supplement SUPP.md`), so `quote: null` is only for an absence. A
proposal's evidence that cites `stage-report.md` cites the report this call writes, whichever attempt it is.

## Rules

- IDs start with the skill's prefix and are unique within the file: IC integrity-check, RF
  reference-check, RP reporting-check, PR peer-review, PF policy-fit, JS journal-select, JA
  journal-adapt, PE prose-edit, DS deslop, ST story, FG figures, IM improve, RR reviewer-response, RM
  revision-marks, MP mark-people, CA coauthors, AM argument-map. Collect namespaces a clash it still finds (`RP.RC-1`) rather
  than lose a record.
- One record per distinct problem. Group a root cause with its symptoms; never one record per scanner
  hit. Repeats across skills are expected: the merge step joins them. Peer review's records end their `detail` with the
  referee concern IDs they merge ("(EV-1, SK-3)"), which the dashboard links to the referees' reports.
- `quote` is copied from the authoritative manuscript exactly, never paraphrased. An absence has
  `quote: null` and says in `looked_in` where the skill searched; collect adds the places to the finding's
  detail. A finding about a text the run itself wrote (the outside reader's stops on the corrected version)
  quotes that text and names the file in `quoted_in` (`comprehension.py check` writes it for a `--passages-only`
  reading); `stage_check.py` checks the quote there, revision marks stripped, instead of in the run's inputs.
- A dismissal that clears a passage against the project's code names its one entry in the integrity check's
  code-claims ledger (`claims`), where the file and line are; several passages are several dismissals.
- `confidence: confirmed` means the skill verified the problem against the manuscript, the project's
  code or files, or a source it read; `candidate` means it needs the authors or a check that could not
  run. A simulated reader's concern is confirmed only as reader feedback, never as a scientific error.
- `severity`, one scale for every skill and script, with the words the authors see:

  | Value | The authors read | Meaning |
  |---|---|---|
  | `blocker` | Blocker | a confirmed scientific defect or a verified submission barrier |
  | `major` | Major | would change a referee's view or a reader's trust |
  | `minor` | Minor | worth fixing, at low stakes |
  | `info` | Optional | a style preference, possible improvement or additional experiment |
  | `unknown` | Could not be checked | the check could not run or the evidence is missing |

  Words other scripts and seats use map onto it: `optional` → `info`, `uncertain` and `not_assessed` →
  `unknown`, `serious` → `blocker`, `important` → `major`. Collect applies the same mapping.
- `quote`: at least three words, as many as it takes to find the passage once in the manuscript.
- **Comprehension.** A term used before the paper defines it, a sentence a reader could not parse, a number that
  sets a rule given without its reason, or two sentences with no relation between them, in a section the recorded
  audience reads (manuscript-story's `comprehension.py` drafts them from the reader from outside the field), is a finding of category
  `Comprehension`: at least `minor`, never `info`, since a reader stops there; it needs no decision of the
  authors (`decision: false`, with the fix as `action`: the definition moved to the first use, the link, the
  split), so under `edits: apply` the stage that owns it applies the fix. Five or more in one section, or one that
  made a reader of the recorded audience leave, make the section's own finding `major` ("written for a narrower
  reader than the recorded audience", with the count). `stage_check.py` holds the stage to it.
- **Hand-offs.** A finding a stage leaves for another stage to fix names it: `"owner": "manuscript-story"`.
  The owner answers each finding handed to it in a top-level `answers` list of its own findings.json:
  `{"id": "PE-3", "from": "manuscript-prose-edit", "answer": "done | proposed | declined", "records": ["ST-4",
  "ST-C2"], "why": "required for declined"}`. `stage_check.py` refuses to let the owner finish while a finding
  handed to it in a findings.json already written has no answer, and `stage_check.py RUN --handoffs` lists every
  unanswered one in the run. "Left to the story stage" in a report's prose, with no `owner`, is a hand-off nobody
  receives. A stage still writing puts the answers in its items file (`answers:`); a stage already written answers
  with `stage_findings.py answer --run RUN --skill SKILL --id PE-3 --answer done --record ST-4` (or an items file's
  `answers:`), which writes its next findings.json with the answers added and its findings as they stand. A
  `--record` names the stage's finding or its proposal (`ST-C4`) that carries the answer.
- `stage` follows [Order the work by when it can be done](../../manuscript-integrity-check/references/author-priorities.md#order-the-work-by-when-it-can-be-done):
  `now` (the science and the evidence), `writing`, `journal` (depends on the chosen journal), `final`
  (archives, declarations, versions: before submission only).
- `decision: true` marks a choice only the authors can make: the held decisions of
  [author priorities](../../manuscript-integrity-check/references/author-priorities.md#scope-iteration-and-review)
  (a change of direction, which figures the paper has, a venue's rules before the choice, new analyses or
  data, a fact only they have, a policy conflict) and the choice between more evidence and a narrower
  claim. A correction the evidence settles is not a decision, and neither is a failed check.
- `options`, on a `decision: true` finding that offers a choice: two to six alternatives, each one sentence
  that says the whole change on its own, as an instruction ("Keep the paragraph with the bridge (ST-C1)", "Cut it to
  one sentence beside the downloads, the rest to the supplement", "Leave the MCP server out until it has users").
  Each becomes its own button in the Decisions pane and a numbered line in the To-do tab and the reviews, so the
  authors' answer names one; never "the first" or "as above". `action` still says what to do in prose and may name
  the option you recommend. A decision with one way forward has no `options`; its `action` is that way. Without
  `options` the pane reads the alternatives from the `action`'s "Choose: a, b, or c" or "Either a, or b", which
  fails on alternatives that hold commas of their own. `stage_check.py` refuses `options` on a finding that is no
  decision, a single option, more than six, or the same one twice, and an `action` that offers alternatives
  ("Choose: a, or b") with no `options`.
- `option_texts`, with every `options`: the text each option gives, since authors choose between passages they can
  read, never between descriptions of them ("Restore privacy as the lead" tells them nothing without the Abstract it
  makes). At least one record per option, by its number in `option`, each with its `section` and one of:
  - `before` and `after`: the passage as it stands, verbatim, and as it would read, both whole. An addition has
    `after` and its `anchor` (the verbatim passage it goes after) and no `before`; a deletion has `before` alone.
  - `before` and `unchanged: true`: the option changes no text, and this is the passage it leaves.
  - `now` and `instead`, for a figure, a move or work still to be done: what is shown now and what would replace it
    ("Figure 4, a bar chart of run times" / "a screenshot of the report page"; "Section 3.5, in the main text" / "the
    same text as Supplementary Note 2, with one sentence left in its place"); `before` beside them quotes the text
    concerned.

  An option that touches several passages has several records. Never cut a passage with "..." or leave a stand-in
  (`[AUTHORS: ...]`) in `after`. The Decisions pane, the To-do tab, the Word review and the Google Doc comments show
  the texts under each option. `stage_check.py` refuses an option with no record and a `before` or `anchor` that is
  not in the run's inputs. `stage_findings.py add` takes them as `--option-texts FILE` (a YAML or JSON list).
- `evidence[].path` is relative to the skill's run folder, or absolute; each `quote` must occur verbatim
  in that file. Cite the report's sentence for the finding, and add the code file, command output or
  source page when that is what settles it. Collect refuses an inventory whose quotes are not in their
  files.
- `changes` uses the inventory's change record ([data-contract.md](data-contract.md#changes-and-evidence))
  for proposals a skill drafted; applied edits are recorded with `runs.py change` and collected from the
  run manifest. A proposal's `before` is copied from the working copy exactly; an addition has `before:
  null` and `anchor`, the verbatim passage it goes after, so the corrected version can place it. A move is
  two records with the same summary: the deletion where the text was (`after: null`) and the addition, with
  its anchor, where it goes. A record whose before and after are the same text changes nothing. A proposal
  for another file than the manuscript (a supplement) names it in `document`: the file's name as the run
  took it in, or its path as the project lists it (`supplementary/paper.supplementary.md`), which names the same
  file; collect keeps the file name. Its before-text or anchor occurs exactly once in that file's clean text. Change
  IDs take the skill's prefix and a C (`PE-C1`, `ST-C4`), so the Word export can sign each tracked change
  with its stage.
- Every change gives `why`: one to three sentences on what was wrong with the passage and why this wording
  fixes it, naming the rule, check or finding it rests on ("The Abstract gives 6.1 million variants; Table 2
  and the Methods give 6,138,868, so the Abstract now quotes the measured count"). The `summary` is a title;
  the dashboard shows `why` beside every edit, and an edit with neither `why` nor a linked finding says so.
  Its evidence quote is the report's sentence that gives the reason, not a heading.
- A question the authors must answer about a proposal goes in its `question` (or a `comment` ending in a
  question mark): `runs.py proposals` holds such a proposal for them, while a plain `comment` is a note that travels
  with the edit. A proposal that depends on another (a figure's citation and its legend, a definition and its later
  uses, a reference entry and its citation) names it in `needs: [FG-C2]`, and the two pass or are held together. The
  proposal reads complete without the answer. Never a placeholder in `after`: `[AUTHORS: ...]`, `[TODO]`,
  `XX` or a stand-in value could reach a submission
  ([author priorities](../../manuscript-integrity-check/references/author-priorities.md#questions-for-the-authors-are-comments-never-text)).
- Categories, in these words: References; Claims and evidence; Numbers and statistics; Methods and
  reproducibility; Text versus code; Reporting and availability; Figures and tables; Writing and
  clarity; Story and structure; Misplaced detail; Ethics, privacy and scope; Journal fit; Submission package.
  Misplaced detail is a passage in a section whose job is another's: procedure or a measured result in the
  Abstract or the Introduction, a result in Methods, procedure in Results, a result first stated in the
  Discussion, a contribution framed by how its data were prepared. Its summary names the direction and its
  `action` the section the detail moves to and what stays behind
  ([section roles](../../manuscript-integrity-check/references/section-roles.md#the-finding-misplaced-detail)).
- Three stages add an object of their own beside the findings, which collect carries into the inventory:
  manuscript-story's `story` (its SKILL.md, "What goes to the dashboard"), manuscript-figures' `figures`
  (its SKILL.md, section 4; [data contract](data-contract.md#figures)), with image paths relative to the
  stage's folder, and manuscript-coauthors' `coauthors`, the co-authors' comments on the previous release and
  how this one answers each ([data contract](data-contract.md#co-authors-comments)), with its ledger named,
  never located.
