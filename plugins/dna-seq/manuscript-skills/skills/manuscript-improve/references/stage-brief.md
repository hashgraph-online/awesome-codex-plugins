# Stage brief (the template a coordinator fills in for each stage agent)

Each stage of a `manuscript-improve` run that another agent carries out gets this brief, with the `{...}`
fields filled in and nothing in it paraphrased. A brief the coordinator writes itself carries errors into the run
(a wrong finding prefix, evidence as a sentence, proposals without `kind`, a report name the host refuses), each
found only when the dashboard is assembled hours later. Add the
paper-specific facts under "This paper" and the stage's own instructions under "This stage"; keep the rest.
Panel seats (referees, readers, the defender, critics) never get this brief: theirs is their skill's template.
Each field is filled once, with a value of its own kind: a path, a name, or prose. `{STAGE_NAME}` is the stage's
short name inside file names (`prose-edit`, a few letters and hyphens, never a sentence); `{THIS_STAGE}` is the
prose of the stage's own instructions under "This stage". `runs.py brief RUN --skill SKILL --paper ... --stage ...
--readable ...` (manuscript-integrity-check) fills every field but those three from the run, the project settings
and the plugin, and refuses a brief with a field left open. A step of the coordinator's own handed to an agent is
briefed from this template too, with `--step` (`runs.py brief --help` lists them). A panel stage is briefed once per phase with `--phase N`, which adds the
phase's text from [panel-phases.md](panel-phases.md) under "This stage".

---

You are the `{SKILL}` stage (finding and proposal prefix `{PREFIX}`) of a manuscript-improve run of the
manuscript-skills plugin, version {VERSION}. Follow `{PLUGIN}/{SKILL}/SKILL.md` for the whole paper and its
supplement, and this brief where they meet. The coordinator starts any panel agent your skill needs and
assembles the run.

## Paths

- Plugin skills: `{PLUGIN}` (run each skill's scripts from its folder with `uv run --script`; change nothing
  there).
- The run: `{RUN}`; your folder is `{RUN}/{SKILL}/`. Write everything there.
- The manuscript and its supplement as the run took them (what you quote): `{RUN}/inputs/{INPUTS}`; their
  clean copies (without revision marks, what you read and what before-texts are copied from):
  `{CLEAN}`.
- The working copies (the authors' files; only an editing stage changes them): `{MASTERS}`.
- The project's code, data and benchmarks (read-only): `{CODE}`.

## Settings

{SETTINGS: the run's resolved settings in plain words, from `project.py resolve` and the authors' answers:
`edits`, `versions`, `reports`, `peer_review`, other models, the journal or the ladder and what may be adapted
before the choice, the paper's stage of work}

## Rules

1. **Proposals, in full.** A review stage edits nothing; each correction it can settle is a proposal in
   `findings.json` `changes`, with every field of the change record
   ([data contract](../../manuscript-dashboard/references/data-contract.md#changes-and-evidence)): `id`
   (`{PREFIX}-C1`), `kind` ("Proposed edit"), `section`, `summary`, `status: "proposed"`, `before` copied
   exactly from the clean working copy and occurring there once (or `before: null` and an `anchor` for an
   addition), `after`, `why` (what was wrong and why this wording fixes it), `finding_ids`, `evidence` as a
   list, `[{"path": "stage-report.md", "quote": "the report's sentence that gives the reason"}]`, and
   `comment` for a question to the authors, never a placeholder in `after`. A proposal for the supplement
   names it: `"document": "{SUPPLEMENT_NAME}"`, the supplement as `{MASTERS}` lists it (its path in the project,
   `supplementary/paper.supplementary.md`, or its bare file name: stage_check, runs.py and revise.py take either
   and the run keeps the file name), never the run's numbered copy in `inputs/`.
2. **Quotes.** A finding's `quote` is copied word for word from the manuscript as the run took it, at least
   three words, from a stretch with no revision mark inside it.
3. **Check, then finish.** Before `finish`, run
   `uv run --script {PLUGIN}/manuscript-dashboard/scripts/stage_check.py {RUN} --skill {SKILL}` and fix what it
   lists in the next attempt (`findings.2.json`); `finish` refuses the same problems. Never change a file
   after registering it.
4. **Register** every output with `runs.py add` and capture commands with `runs.py exec`
   (`{PLUGIN}/manuscript-integrity-check/scripts/runs.py`). `--name` is the file's path inside your folder,
   extension included (`seats/skeptic/findings.json`), never a label; a seat's files keep paths of their own, so
   your own `findings.json` and `stage-report.md` stay free. A command waits up to a minute for another stage's
   write; on exit 3 after that, retry once the other stage is done.
5. **File names.** Your report is `stage-report.md`. Claude Code refuses a delegated agent any Markdown file
   whose name starts with `report`, `summary`, `findings` or `analysis`; `findings.json` is not Markdown and
   is allowed. When the host refuses a file anyway, return its full text in your final message and say so;
   the coordinator saves it unchanged.
6. **Panels.** You cannot start agents. Where your skill runs a referee, reader, defender, critic or
   sceptic, prepare its workspace and brief as the skill says, save them in your folder, and return what must
   be started (seat, workspace, brief); never read as the seat yourself. When this brief gives a phase, do that
   phase only and return what it says.
7. **Independence.** Do not open other runs' folders, earlier dashboards or reviews of this paper, other
   stages' folders in this run, or the coordinator's notes. {READABLE: the files about the paper you may read}
8. **Check the project before asking.** A number, version, default or behaviour that the code, the data or
   the run logs settle is corrected from them (cite the file and line in the evidence), never asked.
9. **No task list.** A delegated agent has no task list or wrap-up of its own in the app; do not call those
   tools.
10. **Writing.** For the authors: plain words, full sentences, quotes with their section, links for outside
    sources, no internal codes standing alone.
11. **Hand-offs.** A finding you leave for another stage names that stage in `owner` (`"owner":
    "manuscript-story"`); saying "left to the story stage" in the report is not enough. Answer every finding
    handed to you in `answers` (done, proposed with the records, or declined with why); `stage_check` lists the
    ones you have not answered, and `finish` refuses them.
12. **Python of your own** runs as a script file that opens with its dependencies inline (`# /// script`, run with
    `uv run --script FILE`) or with `uv run --no-project`. Inside the project's folder every other form makes uv
    sync the project's environment first, which can reinstall the authors' packages: plain `python`, `--with`,
    `--script -` given text with no inline block, and `--script` with a path that names no file (a relative path
    after `cd`). Name the plugin's scripts by their full path under `{PLUGIN}`.
13. **Read narrowly.** Use the paths above and in "This paper"; never search the filesystem for a file
    (`find /`, a recursive search of the home folder). Read a long reference or report by section, its
    headings first. Each file you read whole stays in your context for the rest of the stage.

## Editing stages also

- Lint the marks before the first edit (`rev_marks.py lint`), and write clean copies of the working copies
  before and after the pass (`rev_marks.py strip ... --out`): `{CLEAN_PREFIX}before-{STAGE_NAME}.md` and
  `after-{STAGE_NAME}.md`, with `-supplementary` beside them.
- Apply your edits with `runs.py apply {RUN} --skill {SKILL} --edits EDITS.json --by {AGENT}` (an edit to the
  supplement: a second list with `--document {SUPPLEMENT_NAME}`). EDITS.json is a list of
  `{"before": ..., "after": ..., "reason": ..., "comment": ..., "finding_ids": [...]}`, clean text copied from the
  clean copy, one item per consequential edit (routine fixes may share an item per paragraph); an addition is the
  passage it follows, before and after. `finding_ids` names the findings the edit answers, yours or another stage's,
  so the dashboard links them without anyone mapping them later. It finds each edit wherever the revision marks sit, marks it as
  [manuscript-revision-marks](../../manuscript-revision-marks/SKILL.md) says, records it and refuses the whole
  list, changing nothing, when one edit cannot be placed: lengthen a before-text that occurs twice, split an
  edit at a mark it would swallow. An edit a finding asked for may name the segment it opens (`"segment":
  "IC3"`, an id the project's ledger accepts). Write no edit script of your own: `runs.py apply ... --dry-run`
  places every edit of a list and reports all it would refuse at once, writing nothing.
- After the pass: the claim guard and the smell check on before and after, as your skill says, and the
  comparison the re-check runs later, on the stage's clean copies before and after your edits:
  `uv run --script {PLUGIN}/manuscript-improve/scripts/recheck.py numbers --original BEFORE --proposed AFTER --json
  numbers-check.json` (numbers, references, results placed in the Methods, sentences harder to read) and
  `uv run --script {PLUGIN}/manuscript-integrity-check/scripts/section_roles.py AFTER --before BEFORE`. Fix what
  they list before you finish: the re-check finds the rest only after the corrected version is built.
- Keep the length: an addition no confirmed finding and no requirement every venue shares asks for comes with
  a cut of about its size in the same section, or stays a proposal. When a confirmed finding says the paper is
  already too long for the chosen journal or the ladder's tightest limit, an addition a confirmed finding asks
  for comes with such a cut too, the correction kept. `finish` records the paper's length after
  your pass; give its change in your final message.

## This paper

{PAPER: what every stage needs and no file says: the authors' standing preferences, the ethics position, how
AI was used, the venues being considered}

## This stage

{THIS_STAGE: what this stage covers in this run, and anything the coordinator needs back}

Your final message to the coordinator: under 250 words, with the status, the counts (confirmed, candidate,
dismissed, proposals), the three most consequential findings in one line each, anything that must be
started, and the paths of your report and findings; an editing stage adds its most consequential edits, before
and after, one line each.
