# Project setup and inspectable skill runs

Read this when starting any manuscript skill, including one invoked directly. It governs saved project
choices and delivery; the skill still governs its scientific work. Commands below are relative to
`manuscript-integrity-check/`; use the equivalent sibling path from another skill. In every skill, a script path
such as `scripts/runs.py` or `../manuscript-prose-edit/scripts/guard.py` is relative to the skill's own folder
(`skills/manuscript-integrity-check/`), never to its `scripts/` folder: run from elsewhere, join it to the skill's
folder. Always run a script with `uv run --script PATH`. A PATH that does not exist makes uv look for a project in
the plugin's folder and try to change its `.venv` (under Codex, installed read-only, it fails with "failed to remove
directory .../.venv/lib"); that error means a wrong path, never something to fix in uv. `runs.py exec` refuses
such a command before it runs and names the path meant. Python of your own (a check, a count) runs the same way,
as a script file that opens with its dependencies inline (`# /// script`), or with uv's `--no-project`. Inside the
authors' project every other form first syncs that project's environment and can reinstall its packages: plain
`python`, `--with`, `--script -` given text with no inline block, and `--script` with a path that names no file (a
relative path after `cd`). The scripts run the same
on Linux, macOS and Windows (`uv run --script`, paths with either slash); shell lines in these skills are
written for a POSIX shell, so in PowerShell write a variable as `$V = "..."` and a line continuation as a
backtick.

## Ask once for a manuscript project

Run `uv run --script scripts/project.py resolve AUTHORITATIVE_SOURCE --json`. For a connected document,
also give `--project LOCAL_PROJECT_FOLDER`. Use the authoritative source, not a temporary reading copy.

On first use, ask one short batch only for the missing `questions` returned by the resolver:

- Which folder/files or connected documents are the authoritative manuscript and supplements?
- Which code repositories are connected? None or unknown is a valid answer. Do not require code for a
  prose-only task. A code location is context, not permission to edit it.
- Where should the review outputs go? Recommend a concrete `reviews/` folder in the manuscript's folder,
  with the resolver's reason: the runs stay with the paper, where the authors and co-authors look, and
  later runs and the next revision reuse them. For cloud storage, establish its URL and a local working
  folder; the helper does not upload files.
- How should the skills work? These are the resolver's `preferences`, the settings nobody has chosen for
  this project or globally: `edits`, `versions`, `reports` and `keep`. Ask them as one question that names
  each recommended answer with its `why` (routine and evidence-backed fixes applied, the rest proposed in the
  corrected version, nothing to approve one by one; edits written into the manuscript file, with the
  earlier version in git or a backup beside it; reports saved in the run with the headline in the chat;
  every intermediate file kept, because later steps and the dashboard read them and every finding can be
  traced back), so that "yes" accepts them all and the authors change only what they want. Name the other
  choices people ask for: report only (`edits: none`) and a new file for each version (`versions:
  immutable`). Save what they answer with `configure --edits ... --versions ... --reports ... --keep ...`.

Use answers already supplied in the conversation or project instructions. Show inferred locations in
the batch rather than asking the author to rediscover them. Continue independent read-only work while
required answers are pending. Preferences never hold up a run: until they are answered the defaults
apply, unsaved, and the next run asks again. "Use your recommendations" is an answer, saved like any
other. Do not silently turn a guess into a saved author choice; setup copies only the choices saved
globally, never the defaults.

If the global settings file cannot be read, `resolve` still answers: it reports `settings_error`, works
under `edits: propose` and `versions: immutable` unless this manuscript or the conversation chose otherwise, lists repairing the file
once in `decisions`, and the run starts as usual. The file is never rewritten.

Save stated choices with `project.py configure PROJECT_FOLDER --manuscript SOURCE --code CODE_FOLDER
--output-dir reviews --edits apply --reports file --keep everything`, giving only the settings the
authors answered. Repeat `--manuscript` for supplements and `--code` for multiple repositories;
use `--no-code` or `--unknown-code` when that is the answer. Locations are relative to PROJECT_FOLDER. A supplied manuscript folder needs its main source file
identified before a run can snapshot it; code locations may be folders.
`--document URL` records a connected document, and `--output-url URL` a cloud destination. A connected
manuscript can itself be a `--manuscript URL`: export its current version to a local reading copy (Markdown
or plain text keeps the dashboard readable) and give it with `configure PROJECT --manuscript URL
--reading-copy FILE`, or per run with `runs.py start URL --skill SKILL --project PROJECT --reading-copy FILE
--connected-version ID`. The run snapshots the reading copy with the URL and the version. Without a reading
copy for the main manuscript, `start` creates no run and says so; a connected supplement without one is
named in the run index as not snapshotted.

The local `.manuscript-skills.yaml` is the project configuration, not another manuscript version or
the scientific shared record. Every skill finds the nearest one or uses an explicit `--project`.
It records manuscript sources, code locations, the output root and choices for this project. Keep it
outside run folders. It preserves unrelated keys when updating an explicit choice.

## Reuse choices and resolve actual conflicts

Precedence: explicit current conversation instructions, project choices/instructions, global settings,
then defaults. `project.py resolve ... --reports chat --edits propose --keep results` applies a conversation
override without saving it; the same options on `configure` save an explicit lasting project choice.
Project setup copies the choices saved globally into the new project, so a later global change does not
silently alter an existing manuscript's choices; it never copies a default nobody chose. A global change is
for other projects unless explicitly applied here.

Do not repeat setup for another skill, a resumed run or a new revision of the same paper.
When the author explicitly identifies a new revision as this same manuscript, update the relevant source
with `configure` while retaining other sources and saved choices; do not create a new project or ask
for the same code/output answers again. Re-ask only
when the author explicitly wants a change or the resolver finds a material inconsistency: a missing
source, a requested paper outside the mapping, or an inaccessible destination. State the exact conflict
and ask only the necessary question. A blocked URL or disagreement between reviewers is a finding to
record, not a reason to restart setup. Independent checks continue while a mapping conflict is resolved.

`peer_review` is a project setting: `auto` (default) runs formal referees for a whole-manuscript
improvement workflow; `on-request` runs them when requested; `off` skips that optional stage. A focused
skill never expands into full peer review because of this default. A story task still runs its
readers (the default three, or the readers saved for the project). Explicitly asking for referees overrides `off` for that invocation. Save a lasting choice with
`configure PROJECT_FOLDER --peer-review on-request`, not a made-up global YAML key.

Who reads the paper is the authors' choice too: `configure PROJECT_FOLDER --reader "clinician: a hospital
physician who orders genetic tests" --reader ...` saves the story panel's readers, and `--referee` adds
up to two custom referee seats; `--default-panels` returns to the default seats. Which models read it is
theirs as well: `--other-model codex/gpt-6.1-sol` (repeatable) saves the other models the panels' seats also
run on ([manuscript-other-models](../../manuscript-other-models/SKILL.md)), and their agreement to send the
reading copy to those providers; `--one-model` forgets them. Never set it without their asking.

Where co-authors comment on Google Docs, the project file also remembers the Drive side
([manuscript-coauthors](../../manuscript-coauthors/SKILL.md)): `--drive rclone|folder|connector`, with
`--drive-remote` and `--drive-folder-id` (the shared folder's id or link) for rclone or `--drive-folder` for
the folder Drive for desktop syncs, `--round-folder v{round}`, `--release-build` (the project's own .docx build),
and `--release-doc PATH=Title` and `--release-file PATTERN` for what a release uploads; `--no-coauthors`
forgets them. They are saved as the `coauthors` block, whose `rounds` (each round's base commit, release
date, Doc links, circulation dates and each `sync` of its Docs' edits into a later round) `rounds.py` keeps. Asked once, when the authors first mention
co-authors on Drive; never again for a later round.

For linked papers use `--related-manuscript LOCATION` and record their relationship in the scientific
shared record. Companions keep their own project choices. Read both when publication order, overlapping
claims, cross-citations, shared releases or preprint updates depend on the relationship.

## One run, one folder per applied skill

Start a run after its destination is established:

```bash
uv run --script scripts/runs.py start SOURCE --skill manuscript-story
```

The command prints the absolute run directory, `RUN` below. It saves source snapshots/hashes, effective
settings and a run index. Reuse RUN for every companion skill and for a continuation; a new execution
gets a unique directory. Add each newly applied skill with its first artifact or command. Only the
coordinating agent updates the manifest; reader/referee agents write their own reports and the parent
registers them sequentially. The helper also locks the manifest: a concurrent writer exits 3 without
changing evidence. Retry after the active operation ends. Interrupted command logs are retained and
registered by the next attempt, with their unknown original exit status clearly stated.

In Claude Code, when the plugin's `show_run` tool (`mcp__manuscript-skills__show_run`) is among your tools, call
it once with RUN right after `start`: it opens the run's progress pane for the authors. The pane also finds the
run from `runs.py` commands by itself; the call makes sure it opens wherever the run folder is.

Write conclusions, checks and failed attempts under `RUN/SKILL/`, not in a disposable scratch folder.
Each skill gets a generated `README.md` linking its evidence and showing its status. Save the actual
author-facing report as `stage-report.md` (older runs used `report.md`; read either). Only the
skill-root `README.md` is reserved, and no file a delegated agent writes is a Markdown file whose name starts with
`report`, `summary`, `findings` or `analysis` ([why](#files-a-delegated-agent-cannot-create)); source READMEs can be retained under evidence subfolders. Beside the report, write the same
findings as `findings.json` ([stage findings](../../manuscript-dashboard/references/stage-findings.md)):
one record per distinct problem with its verbatim passage, severity, stage and evidence, plus what was
dismissed and what could not be checked. `manuscript-dashboard` counts the run from these files and
never infers that a skill without one found nothing. Register outputs, including files
already written there (give `--name` a path inside the skill's folder, `figures/figure-3/view.png`, when
several files share a name; it is a file's path with its extension, never a label, and `runs.py add` refuses one
that drops the extension or would put a seat's file on the stage's own `findings.json` or `stage-report.md`):

```bash
uv run --script scripts/runs.py add RUN --skill manuscript-story --file REPORT --role report --name stage-report.md
uv run --script scripts/runs.py add RUN --skill manuscript-story --file READER --role reader --seat skimmer --isolation fresh-agent --name readers/skimmer.md
uv run --script scripts/runs.py exec RUN --skill manuscript-story -- uv run --script METRICS SOURCE
uv run --script scripts/runs.py issue RUN --skill manuscript-story --kind contradiction --message 'Explain the actual disagreement and its consequence.'
```

A check that exits 1 (3 for `recheck.py`) to say it listed what it found (`number_check.py`, `check_availability.py`,
`support.py`, `guard.py`, `reader_metrics.py`, `comprehension.py`) is recorded by `exec` as `listed`, not as a failure;
for another such command, pass `--listed CODE`. Read what it listed; write no note that it did not fail.

An issue of kind `setup` is something the authors could set up for a better run, such as a connector to enable or
a token to add: record it in one sentence that says what is missing and how to enable it in this host, and go on.
The progress pane lists it under "For a better run (nothing waits for this)" and toasts it when it appears, and
the closing message repeats it once. It is never a question that holds the run.

Use `--seat potential-user` and `--seat informed-outsider` for the other story readers. For formal peer
review, retain three distinct `referee` reports with their seat names, plus `defence` and `adjudication`
artifacts. For the documented two-seat quick pass, use `seat` artifacts named `desk-editor` and
`evidence-statistics` with defence and adjudication, plus the short `report` that `finish` requires, then
`finish ... --review-mode quick`; these are findings, not fabricated full referee reports. `--review-mode invited` labels invited-referee work.
Preserve reader/referee task briefs and the reading copy. Register reusable checks as `check`
and source/edited comparisons as `comparison`. Preserve blocked sources, disagreements, failed commands,
their interpretation and any later resolution. `exec` records attempt metadata before launch and streams stdout/stderr directly to durable files;
it records the true exit code on completion, and prints the last 20 lines of the output and of the errors (`--tail N`,
before the `--`) with the files that hold them whole: read the result there, without opening the files. Interrupted attempts keep their partial output and unknown exit status; it never treats a zero exit code as scientific validation. Retain a failed attempt when rerunning
successfully. Evidence cannot be silently overwritten; register the next attempt under a new filename.

### Progress records

A run takes hours, and the authors follow it through `run.json` and the run index, or a progress view that
reads them. These records say where the run stands. They are optional (a run without them still validates),
and the coordinating agent writes them, like every other record:

- **The plan.** `start ... --plan STAGE`, repeated in order, names the stages the run means to run: skills,
  and in an improvement run the coordinator's own steps `revise`, `corrected`, `recheck` and `handover`.
  When the stages are chosen after the run has started, `runs.py begin RUN --skill manuscript-improve --plan
  STAGE ...` replaces the plan. A planned stage the run skips is finished `not_run` with its reason.
- **A stage starts.** `runs.py begin RUN --skill SKILL` as the stage starts, before its agent is briefed or
  its first command runs, so a stage that has recorded nothing yet shows as running and its time counts
  from its start. A second `begin` keeps the first start. A stage never begun starts with its first
  record, and the skills given to `start --skill` start with the run.
- **A stage finishes.** `finish` records when, and the counts of the stage's newest `findings.json`: its
  findings, its proposals (`changes`) and the decisions for the authors (`decision: true`).
- **The coordinator's own stages.** `runs.py stage RUN --name revise|corrected|recheck|handover --status
  running` when one starts, then `--status completed`, or `partial`, `blocked` or `not_run` with `--reason`.
  A stage done again (a rebuilt corrected version) is set `running` again and keeps its first start.
- **The run waits for the authors.** When the run stops until the authors answer (a requested checkpoint,
  an interview, a question that blocks the next stage), `runs.py wait RUN --question TEXT`, one `--question`
  per question, before asking; the run index lists them. `runs.py resume RUN` when the run goes on, answered
  or not. Never record a wait for a question the run does not stop for, such as the decisions listed in the
  handover.

```bash
uv run --script scripts/runs.py begin RUN --skill manuscript-prose-edit
uv run --script scripts/runs.py stage RUN --name revise --status running
uv run --script scripts/runs.py wait RUN --question 'Which journal should the paper go to first?'
uv run --script scripts/runs.py resume RUN
```

### End-of-stage checklist

Every skill that finds or changes something, run alone or as a stage of `manuscript-improve`, ends with the
same five steps before `finish`:

1. **The report**, `RUN/<skill>/stage-report.md`, written for the authors ([writing for the authors](author-priorities.md#writing-for-the-authors)).
2. **The smell check on the report**, from the skill's folder:
   `uv run --script ../manuscript-deslop/scripts/style_profile.py RUN/<skill>/stage-report.md --report --check`;
   rewrite what it lists, then reread the report against the pattern list it prints.
3. **`findings.json`** beside the report, with the skill's prefix ([stage findings](../../manuscript-dashboard/references/stage-findings.md));
   an empty `findings` list is valid when nothing was found. `finish` checks it with
   `../manuscript-dashboard/scripts/stage_check.py` and names each record the dashboard could not use; run
   the check first and fix what it lists in the next attempt (`findings.2.json`). Write each finding once, in
   an items file, and let `../manuscript-dashboard/scripts/stage_findings.py` write both the report's list of
   findings and `findings.json` from it, so the report's prose and the records never disagree. Write the items
   file whole, or add a finding at a time with `stage_findings.py add ITEMS.yaml --skill SKILL --paper PAPER.md --id ... --summary ... --detail ...
   --action ... --quote ... --severity ... --stage ...`, which checks it as it goes in; a file already written is
   never re-added one by one, since the write checks every finding again anyway; the write then runs
   `stage_check.py`'s refusals on the drafted records before anything is written.
4. **Every applied edit recorded**, best applied and recorded in one step with `runs.py apply RUN --skill SKILL
   --edits EDITS.json --by NAME [--document SUPPLEMENT]` (a list of clean before/after pairs, each with its reason;
   it finds each in the clean text, written on one line or wrapped as the file wraps it, since a before-text that
   occurs once across the file's line breaks is placed there and listed under `across_line_breaks`, so no script of
   your own is needed to match it; it marks it when the manuscript keeps revision marks, writes the record and
   refuses the whole list, changing nothing, when one edit cannot be placed; `--dry-run` reports every edit it
   would refuse at once, and an edit may give `lines: "12-14"`, the file's lines with its marks left out, in place
   of copying its before-text), or with `runs.py change` for an
   edit made another way: one record per consequential edit, shown in the
   chat; routine edits may share one record per paragraph or section, whose before and after are the whole
   paragraph or section and whose reason names the kind of fix. Never attest `--shown-in-chat` for a change
   that was not shown. An edit nobody recorded stops the corrected version from being built. With
   `versions: immutable` the edits go into the new version `runs.py version RUN` makes (the same file for
   every stage of the run), never into the earlier one; with `edits: none` there are none to record.
5. **`runs.py finish RUN --skill <skill> --status ...`** with the honest coverage. It records when the stage
   finished and the counts of its `findings.json` ([progress records](#progress-records)).

Skills that write no `findings.json` (manuscript-dashboard, manuscript-other-models, manuscript-mark-people,
and manuscript-improve, whose findings are the dashboard's adjudicated inventory) skip step 3. `finish`
refuses a completed or partial stage without it; a blocked one needs only its reason.

Stages that run at the same time and browse each open their own browser tab: a shared tab navigated by
another stage loses the page a stage was reading.

Large downloads and unrelated intermediates can still use scratch. Anything needed to inspect or
reproduce a reported conclusion belongs in the run folder: actual seat reports, check outputs, source
identifiers, coverage, contradictions and failures. Do not retain credentials or unrelated personal
data. A concise combined workflow summary links the per-skill folders; it does not replace them.
The `reports` setting controls how much report text is also shown in chat; run evidence stays inspectable.
The `keep` setting decides only what stays visible once the run ends (see the handover below); a run
records the same evidence whichever it is.
Stable project documents, such as the scientific record and venue planning document, remain in place;
register the version used or produced in this run rather than moving their authoritative masters.

### Several writers, and the plugin under a run

Stages that run side by side register files in the same run: a `runs.py` command waits up to a minute for
another's write before it reports the run busy (exit 3), so a stage need not retry by hand. `runs.py start`
records the plugin the run's scripts come from (`plugin`: version, and in a git checkout its commit and
whether files differ from it); when a stage finishes on another, `finish` records it as an issue on that
stage. Run a whole run from one installed or tagged copy of the plugin, and change the plugin in another
checkout or a worktree: a commit to the checkout a run uses can change the record format under a stage that is
still running.

A run folder may be committed with the paper. Every `runs.py` write keeps `RUN/.gitignore` listing the run's files
over 50 MB (a downloaded supplement, a source's archive), since a forge refuses files of about 100 MB; the record
keeps each one's hash. Keep such a file in the shared source cache or outside the project, never in the paper's
repository.

### Files a delegated agent cannot create

Claude Code's Write tool refuses a delegated agent (a subagent) any Markdown file whose name starts with
`report`, `summary`, `findings` or `analysis`, in any case: `report.md` and `report.2.md` included ("Subagents
should return findings as text, not write report files"). There is no setting for it. That is why a stage's
report is `stage-report.md` and a reader's answer `answer.md`: a delegated agent refused `report.md` loses a
turn and resends its whole report. Name every file a
delegated agent writes accordingly (`skeptic-report.md`, `check.md`, `guard.md` are fine). When some other
host refuses a report file anyway, the agent returns the finished report as text, or leaves it in scratch, and
the coordinator saves it unchanged under the stage's folder and records an issue saying so; it never rewrites
the report while copying it.

## Independent readers and referees

A simulated referee, reader, defender or critic is worth running only if it has not watched the work it
judges being done. The coordinator has: it read the authors' messages, the record, the other stages'
findings and its own edits. Whatever of that reaches a seat (a summary of the paper, a list of known
problems, a hint where to look, what the authors meant, what the run changed) makes the seat repeat the
coordinator instead of reading the paper. These rules hold in every skill that runs a panel
(`manuscript-peer-review`, `manuscript-story`, the deslop reflection loop) and are not optional:

1. **A fresh session per seat, free of the authors' own setup.** Each seat runs as a new session whose only
   context is its brief, started with
   [manuscript-other-models](../../manuscript-other-models/SKILL.md)' `models.py run` on the host's own CLI
   (`models.py run claude --workspace WS --brief BRIEF --model <the host's model id>` in Claude Code;
   `run codex` in Codex), in a copy of its workspace outside every project. A host's own subagent is not
   enough: it starts with the authors' standing instructions and the project's memory, and a referee that
   reads them may leave out an objection to follow a memory rule. The separate
   session leaves both out, and the authors' plugins with them (Claude Code reads no user settings, Codex no
   user config); its `seat-run.json` says what reached it (`standing_instructions`). Only when that cannot run
   here (the CLI missing or refused, its usage limit reached, a sandbox without network) does a seat run
   otherwise: first as a direct model call that carries only the brief, where the host offers one (an API call
   with no system prompt or memory of the authors), which leaves out their setup as the CLI session does;
   else as the host's subagent (in Claude Code, the Agent tool with a general-purpose agent), and the report
   says in "What this review did not have" which route each seat took and, for subagents, that those seats
   carried the authors' standing instructions and memory. Never a `fork` (a fork
   inherits this conversation) and never a message to an agent that has already worked on this paper, except resuming a seat's own
   agent to finish what its own brief asked (a missing report, a coverage line, a field) with a message
   that adds nothing else; a seat that cannot be resumed runs again fresh in a new workspace or is recorded
   as having given none. In other hosts, their equivalent of a new agent. One agent per seat: a reader is never reused as another reader, a referee
   never as the defender. When the authors chose more than one model, a seat also runs as a new session of
   another model's CLI through [manuscript-other-models](../../manuscript-other-models/SKILL.md), in a
   throwaway copy of its workspace: a fresh agent in the same sense, named `SEAT@CLI` (`skeptic@codex`).
2. **The session that can start agents starts them.** A delegated agent often cannot start agents of its
   own (Claude Code's subagents cannot). In `manuscript-improve` the coordinator starts every referee seat,
   reader, defender and critic itself, even when it delegates the rest of those stages; a stage agent that
   cannot start agents prepares the workspaces and briefs and hands them back, and never reads as the
   seats itself.
3. **The brief is the skill's template, filled, and nothing else**: the journal, article type, study
   design, remit, or the reader's description in the authors' words. Give paths to the workspace files,
   never extracts the coordinator chose. Save each brief exactly as sent beside the seat's report.
4. **The workspace is all the seat may read.** It holds the reading copy and what the seat's brief lists,
   and the brief, naming the workspace by its absolute path, tells the seat to open nothing else: no other
   file of the project or the run, no git history, no search for other reviews of this work. A subagent
   starts in the session's folder, so "this directory" would be the whole project. For seats on Codex and
   Gemini that instruction is the only read boundary (they limit writes, not reads); Claude Code enforces it, and
   Antigravity's seat is given deny rules for every folder beside its copy.
5. **Record how each seat ran.** Register its output with `--isolation fresh-agent`, or `--isolation
   one-agent` under the fallback below, and with `--model` (`codex/gpt-6.1-sol`) when the run uses more
   than one model. `runs.py validate` refuses a completed story or peer-review stage
   whose reader, referee, seat or defence output does not say, and the dashboard shows which seats were
   not independent. For a run registered before this rule, `runs.py isolation RUN --skill SKILL --path
   PATH --isolation fresh-agent --basis "..."` records how an output already in the run was produced,
   with what shows it; a record already made is never changed.
6. **Fallback only when the host cannot start agents at all**, or when a seat still fails after one retry
   (that seat alone falls back), not because a stage was delegated, is slow or runs in the background (a
   host that reports completion can run seats in the background). Then one agent reads once per seat, in
   order, writes each seat's answer before taking the next and never revises an earlier one. Record
   `--isolation one-agent`, label each such seat "read by one agent in turn, not independent" in the
   report, and never count agreement between such seats as corroboration.

## Before/after and honest handover

Show exact consequential before/after text, the section and a reason promptly in chat, including full
additions and deletions. Save it as well with `runs.py change RUN --skill SKILL --section SECTION
--reason REASON --before BEFORE_FILE --after AFTER_FILE --shown-in-chat`. The reason is one to three
sentences, what was wrong and why the new wording fixes it, its first a short title: the dashboard shows the
first as the edit's summary and the whole as its reasoning. A reason or question recorded wrong (a count off by
one) is corrected with `runs.py amend RUN --skill SKILL --number N --reason ... --why ...`, never by rewriting the
record: the first wording stays in it, and the dashboard shows the newest. Omit `--before` for an addition,
`--after` for a deletion. Before and after are clean text (a manuscript that keeps revision marks without
them, as `rev_marks.py strip` writes it): collect replays the records on clean copies. An edit to another
input than the manuscript names it with `--document FILE` (a supplement's file name as the run took it in),
so the dashboard replays it on that file and the corrected version, built from the manuscript, leaves it
alone. `shown RUN --skill SKILL --number N` can acknowledge an existing change after
showing it. These flags are agent attestations: the script cannot see or verify the conversation.
A diff link does not satisfy the chat requirement. Classify genuine routine-only changes with a
specific `--routine-only-reason` when finishing, rather than fabricating consequential excerpts.

When the authors are not in the conversation (they left the run to work unattended, or the stage is an agent
that cannot show them anything), record the change without `--shown-in-chat` and never attest it later. The
dashboard handed over at the end shows every recorded edit as a diff with its reason, and `validate --final`
accepts such an edit when the newest rendered dashboard shows it unchanged, listing it under
`shown_in_dashboard`. Say in the summary that these edits are in the dashboard, not in the chat.

A length in a report or the summary (the paper's words, its body against a limit, how much an edit cut) comes
from one counter: `uv run --script scripts/runs.py words PAPER` gives each count with its rule, the file as
`wc -w` counts it, the running text as the run's length line counts it, and the body, abstract, captions and
tables as a journal's limit counts them. Quote the count the sentence needs and name its rule ("the body, 4,812
words as the journal counts it"), so two stages never give one file two lengths without saying why.

Finish each skill with `runs.py finish RUN --skill SKILL --status completed`. Use `partial`, `blocked`,
`not_run` or `reused` with `--reason` giving actual coverage, the obstacle or the reused source. Completed
story and peer-review runs require their respective reader/referee evidence. A report is not complete
because an internal agent finished thinking, a PDF built or a Google Doc synchronized.

Before handover run `runs.py validate RUN --final`. It detects missing/tampered evidence, incomplete
statuses, missing panel artifacts, changed manuscript snapshots without a change explanation and
before/after records shown neither in chat nor in the rendered dashboard. It does not prove scientific correctness, independence of seats,
completeness of edit classification or actual delivery in chat. Review those directly. Partial work can
have a valid handover while the manifest still says `workflow_complete: false`. `validate --final` also checks
that each completed or partial stage has a `findings.json` with a `findings` list. In a run with
`manuscript-improve` it checks the adjudicated inventory (`manuscript-dashboard/findings*.json`), the
corrected version (`manuscript-improve/revision*/proposed*`), the dashboard and its Word file; a missing one
is acceptable only when manuscript-dashboard or manuscript-improve was finished `partial`, `blocked` or
`not_run` with the reason. An edit is shown when the chat showed it (`runs.py shown`) or the rendered dashboard
does; with the authors away and no dashboard, a run finished that way still validates, and its output lists the
edits nobody has seen under `not_shown`, with the reason, for the summary to name.

The deliverables the authors open go beside the manuscript through `runs.py handover RUN`: the newest
dashboard as `<stem>.dashboard.html`, its Word version as `<stem>.review.docx` and the corrected version as
`<stem>.proposed<manuscript suffix>`. For a single-skill run, add `--report <skill>` for
`<stem>.<skill without manuscript->.md`. The dashboard is replaced every run. A different Word file,
corrected version or report copy already there is kept, and this run's copy goes beside it as
`<stem>.review.YYYYMMDD.docx` (then `-2`, `-3`); the command exits 0 and says which file is which. Replacing
the earlier file is an optional end-of-run decision; on a yes, rerun with `--replace-docx`,
`--replace-proposed` or `--replace`. A connected manuscript's copies go to the project folder, named after
its reading copy. Run folders stay under the output folder.

When the effective `keep` is `results`, the last step, after the final validation and after the dashboard
is rendered, is `runs.py pack RUN`. It refuses a run that does not validate; it leaves `run.json`, the
README files, every registered `report`, the newest dashboard and Word file and the newest revision
attempt's `proposed*` and `changes.md` (older attempts are archived), plus any `--keep PATTERN`, moves
everything else into `evidence.zip` with each file's hash, verifies it, and only then removes the loose
copies. `validate` checks packed files
inside the archive. Every other writer refuses a packed run (exit 3): run `runs.py unpack RUN` first to
continue it, add evidence or collect the dashboard again. With `everything`, never pack.

Link the run index and each important report in the reply, state remaining gaps and show consequential
excerpts as the work proceeds. Never label an incomplete reference audit or missing panel complete.
