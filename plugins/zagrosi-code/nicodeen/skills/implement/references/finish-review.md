# Whole-change review

Ordinary plans only; state-first and detached runs keep their own rules. [Direct](direct.md) follows this review
but saves the diff and rulings with its own stages and runs no [rules check](#rulings).

Once the integration receipt is current, and before the final postflight, review the whole change once. Skip it
for a plan with one section whose fresh-context review saw the final diff, and save
`Not reviewed: one section, reviewed fresh` and that section's deferrals as its rulings. Never skip it when a
section's review status is `deferred`, as at `lean` with several sections.

`whole_change_review.state` in `status` says where to resume: `due`, `fixing` once findings are saved, or `done`
once rulings are saved; `whole_change_review.notes` holds them. Saved rulings end the review for the plan, even
if a capture ran after them: finish [Learn](#learn), capture again only when the receipt is stale, then run
postflight. With findings but no rulings, finish their fix wave, including its one re-review of the fixes; never
review the whole change again. A current receipt already covers the fixes made before it.

A sealed plan (plan config `sealed_tests.commitment`) follows the
[sealed tests Finish order](sealed-tests.md#finish-order) first, even when this review is skipped: never edit
them in the fix wave, and after any fix rerun the sealed tests, integration capture and mutation gate before
saving the rulings.

Use [same-host review](../../nicodeen/references/providers.md#same-host-review), on the most capable
[model tier](../../nicodeen/references/providers.md#model-tiers) where the host lets you choose. Wait for
[delegated agents](../../nicodeen/references/providers.md#delegated-agents) before recording or editing what
they inspect. A packet-only review inlines the diff and new files; above the 256 KiB packet cap, split it by
responsibility, and all parts together are the one review. If the user asked for two providers, run
[two reviewers](../../nicodeen/references/providers.md#two-reviewers) once on the whole change and merge both
results before fixing; the rulings name both models, and the host's model re-reviews the fixes.

## Save the change

Save it as `{planning_dir}/implementation/code_review/whole-change.diff`: the working tree within the target
directory, staged new files included, from `whole_change_review.start.commit`, which implement setup saved. List
new untracked files, which the diff omits.

- A null commit means the repository had none: diff from the empty tree. Without a saved start, diff from the
  commit the work started on.
- If the start commit already contains plan commits, such as sections another checkout committed, diff from the
  parent of the earliest one and say so.
- `start.dirty` holds the `git status --porcelain` lines from then, with paths from the repository root: leave
  out the paths holding no file a section owns, and tell the reviewer which others held edits before the work.
- The target branch is the one the work will merge into, as fetched from its remote, such as `origin/main`,
  never a feature branch's own remote copy; if fetching fails, use its remote-tracking branch as last fetched,
  or the local branch when it has no remote, and say so. If you merged or rebased it in since setup and the
  start commit is an ancestor of its merge base with `HEAD`, diff from that merge base instead, unless plan
  commits already landed on the target. Otherwise keep the start commit and name the upstream commits the diff
  includes.
- Without Git, give the reviewer the changed files whole.

Keep every review file in that folder: receipts ignore it, and a file saved elsewhere in the target stales them.
Name each saved review `NAME-review.md`, or `NAME-review.json` for a saved `provider-review` result.

Then scan the same change for weakened checks, even when the review is skipped:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" integrity-scan --planning-dir "{planning_dir}" --target-dir "{target_dir}"
```

It flags weakened or skipped tests, new suppressions, lowered coverage and raised timeouts since the first
`implement-setup`. Its `note` names the default-branch work it left out. If it could not, or on
`integrity-no-base`, a rebase or fast-forward, rerun with `--base` and the commit the saved diff starts from; any
but setup's skips part of the change, adding a blocking `base-moved` flag.

Run `leftovers --target-dir "{target_dir}" --base COMMIT` too. Clear what it finds or say why it stays.

## Brief the reviewer

Give the reviewer:

- the original request, and the plan contract with its `REQ-*` list
- the contracts of `deferred` sections, which no section review saw
- material deviations recorded with sections, each contract amendment `whole_change_review.amendments` lists
  with its finding, and each compatibility re-anchor `whole_change_review.reanchors` lists with its finding: ask
  whether the contract still meets the request and the checks still protect what callers rely on
- the saved diff, the new-file list and any edits left out
- the checks run, with results, and the integrity scan's flags
- the lessons `lessons select` returns with one `--touched` per changed file and the plan review's key words
- the rules that
  `rules select --planning-dir "{planning_dir}" --target-dir "{target_dir}" --stage finish --words "{key words}"`
  selects with the plan review's key words, and its larger `--limit` if it raised one, asking one verdict per
  MUST or MUST NOT rule; raise the limit the same way while `omitted` lists a MUST rule
- a review focus you write: the section interactions and input classes no test exercises, named concretely

Withhold your own claims that the change is correct.

## Fix once

Write `--result`, `--notes` and `--justify` values in your own words, free of quotation marks, apostrophes, `$`
and backticks.

1. Save the reviewer's report verbatim as `{planning_dir}/implementation/code_review/whole-change-review.md` (a
   saved provider-review JSON as is) and check that each finding cites its evidence:

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" review-findings check --report "{report}" --planning-dir "{planning_dir}" --target-dir "{target_dir}"
   ```

   Verify each finding `fix_loop` lists against source and contracts. Mark each unsupported one disputed as
   unsupported, with its reasons, and never fix it unless one fresh check, whose exact failure line you
   predicted, confirms it:

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" review-findings confirm --report "{report}" --planning-dir "{planning_dir}" --target-dir "{target_dir}" --finding "{id}" --expect-failure "{expected product failure line}" -- {check argv}
   ```

   If check refuses the review as `unparsed-report`, or a provider review that did not succeed, rule all its
   findings disputed as unsupported. After `capture-running`, check it again once the running command ends;
   after other refusals, save the review where and as the error says and check it again. A flagged loosening the
   reviewer rejects is a finding. Ordinary plans save every finding, marked confirmed or disputed with evidence,
   under the last section before fixing anything (with none, go to the rulings):

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-progress --planning-dir "{planning_dir}" --section "{section}" --stage review --notes 'Whole-change findings: {model}: {findings}'
   ```

2. Fix confirmed defects in one wave, never editing plan or section files: that stales their records. Under
   [team coordination](../../nicodeen/references/collaboration.md), expand your reservation before editing a
   file no section owns. If a verification allowance cannot cover one more full capture, fix nothing and defer
   them with that reason, unless the user extends it. For each behavioral defect, first add a check to the suite
   and record its failure under the section that owns the file, or the last section for a file no section owns:

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-progress --planning-dir "{planning_dir}" --section "{section}" --stage red --command "{test command}" --result "{observed failure}"
   ```

   Then fix it and rerun that check.
3. If anything changed, capture integration again: that receipt is the green evidence for every fix, and
   postflight rejects a stale one. Meanwhile, give one fresh reviewer on the same model the request, contract,
   findings and rerun results, with the diff of the fixes, naming fixed files no section owns.
4. If the re-review or the capture shows that a fix broke something, wait for any running capture to end and the
   re-review to return, then revert that fix and its check, rule its finding deferred, and capture integration
   again. If a verification allowance cannot cover that capture, ask the user to extend it.

Start no further round. Other re-review findings are disputed or deferred, never fixed.

## Rulings

Give each finding one ruling: fixed, disputed with evidence, or deferred with a reason. Include deferrals that
section records' notes keep, and name fixed files no section owns.

After the fix wave, if any, run the rules check on the rules that cover the change, even when this review was
skipped: one verdict per selected MUST or MUST NOT rule, as [plan review](../../plan/references/review.md) gives
them, except that `followed` quotes an added or removed line of the change, or, when the check warns that it
cannot read the change, a current line of a touched file. Start from the reviewer's verdicts. Change a blocking
verdict only through a fix in the wave or the user's ruling: one you dispute is a disputed finding and still
blocks. Save the verdicts and give the check the same `--words` and `--limit` as `rules select`; it records them
in `rules.json` beside that file:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" rules check --planning-dir "{planning_dir}" --target-dir "{target_dir}" --stage finish --words "{key words}" --verdicts "{planning_dir}/implementation/code_review/rule-verdicts.json"
```

Report each warning, such as a skipped rule source, as a finding, and report not checked, no rules apply and
conforming apart; only `conforming` and `ruled` mean each rule was checked. A `conflicting` or
`requires_decision` verdict left after the fix wave blocks until the user rules, or lets you fix it with one
more capture. Log their ruling in `{planning_dir}/implementation/code_review/rule-decisions.md`, a
[decision log](../../nicodeen/references/elicitation.md#log) whose row is `Decided by: user` and quotes their
words, name its id in `ruling`, and check again; a standing delegation or another agent's message never rules.
The final postflight's `rules` gate checks the recorded verdicts against the change it then reads, and fails
while a rule file or ADR holds text nicodeen could not read: ask the user to fix each file its `unread` warnings
name.

After the fix wave's last capture, if any, save the rulings once under the last section, with the reviewer's
model as [model tiers](../../nicodeen/references/providers.md#model-tiers) records it:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-progress --planning-dir "{planning_dir}" --section "{section}" --stage review --notes 'Whole-change rulings: {model}: {rulings}'
```

- With no findings, the rulings are `No findings.` If the review did not run, write `Not reviewed: {reason}` in
  place of the model and rulings. Either way, add the deferrals that section records' notes keep.
- When `whole_change_review.deferred_sections` lists sections, start the rulings with `Reviewed: ` and each of
  them, comma-separated, such as `{model}: Reviewed: section-01-api, section-02-ui. No findings.` The final
  postflight's `whole-change-review` gate and the attestation count only that declaration, holding nothing but
  section IDs, in the latest rulings, and fail until rulings from a review that ran after the deferred records
  list each; a section named elsewhere, or under `Not reviewed`, stays uncovered.

Give each blocking flag you keep a reason before the final postflight, whose `test-integrity` gate fails while
one lacks it; a reverted flag needs none:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" integrity-scan --planning-dir "{planning_dir}" --target-dir "{target_dir}" --justify "{id}" '{reason}'
```

Report each justified flag and its reason with the Finish summary, along with the rulings and each amendment and
re-anchor. Findings and rulings become `review` events in `implementation/nicodeen-progress.json` (Forge-era
plans: `forge-progress.json`). A passing final postflight also records the
[provenance map](../../../docs/intent-blame.md) that `why` reads; a failure there never fails Finish.

## Learn

Unless a [rules check](#rulings) ran after the last edit to the target, run one first. After the rulings, on
every path, including a skipped or finding-free review, route what the run taught to the cheapest durable form
that would have caught it earlier: each confirmed finding, reverted fix, lesson in the debug record and
surprise. Keep each confirmed defect's regression test, and look for a correction that covers the class.

1. Remove the invalid state or duplicate path through design or types, when in scope.
2. Otherwise use an existing compiler, architecture, lint or static check, with a diagnostic that names the
   supported replacement. Locally and in CI, rerun that check on a counterexample and an allowed control. If
   only behaviour distinguishes them, use the regression test. For a confirmed review finding, link the failure
   and control with [`prevention record`](../../../docs/prevention.md).
3. one line in a standards file the repository already keeps, such as `AGENTS.md`, never an ADR or a rule file
   in `.actual/rules/` or `.nicodeen/rules/`
4. an entry in `{target_dir}/.nicodeen/lessons.md`, or in the Forge-era `.forge/lessons.md` when the target
   keeps its lessons in `.forge/`, as `lessons.md` or `lessons/`, for a lesson that applies across the project;
   one whose `paths` name an area goes in a file directly in that state folder's `lessons/` folder, never a
   subfolder, named for that area, such as `.nicodeen/lessons/jobs.md`:

   ```markdown
   ## Retry jobs must be idempotent
   id: retry-idempotent
   level: MUST
   paths: jobs/**, !jobs/legacy/**
   applies_when: changing jobs/ or the retry queue
   retire_when: the queue deduplicates deliveries itself
   ```

   Write `paths` whenever a lesson concerns specific paths: globs relative to the target folder, `!` to exclude.
   Add `level` (MUST, MUST NOT, SHOULD or SHOULD NOT) with a unique `id` only when the lesson states a rule. A
   new rule binds from the next run's check; after changing an existing lesson's `level` or `paths`, run the
   rules check again.

A deferred finding, a reverted fix, and every lesson once a verification allowance cannot cover one more capture
take only an entry: a check for an open defect fails the suite. The first three forms change the target, so
capture integration again after them, then run the rules check again. Receipts ignore the lessons file and the
`*.md` files directly in `lessons/`, so an entry needs no capture. Under
[team coordination](../../nicodeen/references/collaboration.md), expand your reservation to each file Learn
edits, the lessons files included.

Before adding, run `lessons select` once for the files the new lessons concern and their key words. Retire each
entry whose `retire_when` holds, and merge overlapping ones: keep each file to 30 entries and 12,000 bytes. When
one is full, move whole entries out of it: path-scoped ones to the file for their area, then unscoped ones on
one topic to a file named for it. Keep project-wide lessons in `lessons.md`, which older releases read. The
store has no total cap. `lessons add` writes an entry and refuses a malformed or repeated one. The final postflight's `lessons` gate fails on a missing field, a malformed `id`,
`level` or `paths`, an `id` two entries share, or an exceeded cap. Report what you added, moved and retired.

Once the user accepts a supersession, retire the lesson it supersedes or add `superseded_by:` directly under its
title, naming what replaces it. Leave ADR and rule files untouched, those project wrote in `.nicodeen/rules/`
included: name each one the user should update in the Finish summary.

## Review map

After Learn, build the [review map](review-map.md) from the last integration capture; never capture again for
it. Build it again after a later capture or in a resumed session.

## Review packet

Compact plans only. Build the [review packet](../../../docs/review-packet.md) for the approver each time you
build the map:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" review-packet --planning-dir "{planning_dir}" --target-dir "{target_dir}"
```

Build it before the commit. In an authorized [pull request](../../pull-request/SKILL.md), link the packet and
paste in `review-map-pr.md`. If the commit leaves the planning folder out, rebuild it after and give the user its path. Share user-test exhibits only through its opt-in `--bundle`.

## Attest

Compact plans below the target root only. After a successful final postflight and an authorized commit, build
and verify the [attestation](../../../docs/attestations.md) and commit the statement it writes:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" attest-build --planning-dir "{planning_dir}" --target-dir "{target_dir}"
python3 "{plugin_root}/scripts/zagrosi_skills.py" attest-verify --target-dir "{target_dir}" --statement "{statement_path}"
```

Report build refusals by `error_code`; each names its next step. Never edit records or statements to pass. After
a base merge, capture integration again without `--section`, commit the records, then rebuild.

For a client,
`python3 "{plugin_root}/scripts/zagrosi_skills.py" certificate build "{statement_path}" --target-dir "{target_dir}"`
writes a [delivery certificate](../../../docs/attestations.md#delivery-certificates) beside the checkout to
send, never commit.
