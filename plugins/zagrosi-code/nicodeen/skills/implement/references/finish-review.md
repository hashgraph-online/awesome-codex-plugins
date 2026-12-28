# Whole-change review

Ordinary plans only; state-first and detached runs keep their own rules.
[Direct](direct.md) follows this review but saves the diff and rulings with its own stages
and runs no [rules check](#rulings).
Section reviews cannot see how sections interact. Once the integration receipt
is current, and before the final postflight, review the whole change once.
Skip it for a plan with one section whose fresh-context review saw the final
diff, and save `Not reviewed: one section, reviewed fresh` and that section's
deferrals as its rulings. Never skip it when a section's review status is
`deferred`, as at `lean` with several sections: this review replaces their
fresh reviews.

`status` reports `whole_change_review.state` from saved events: `due` before
any, `fixing` once findings are saved, `done` once rulings are saved;
`whole_change_review.notes` holds them. Saved rulings end the review for the
plan, even if a capture ran after them: finish [Learn](#learn), capture again
only when the receipt is stale, then run postflight. With findings but no
rulings, finish their fix wave, including its one re-review of the fixes; never
review the whole change again. A current receipt already covers the fixes made
before it.

A sealed plan (plan config `sealed_tests.commitment`) follows the
[sealed tests Finish order](sealed-tests.md#finish-order) first, even when this
review is skipped: reveal and run the sealed tests before the integration capture
this review uses, never edit them in the fix wave, and after any fix rerun the
sealed tests, integration capture and mutation gate before saving the rulings.

Where the host supports fresh-context subagents, use
[same-host review](../../nicodeen/references/providers.md#same-host-review);
otherwise use its fallback. If the host lets you choose the subagent's model,
choose its most capable one ([model tiers](../../nicodeen/references/providers.md#model-tiers)). Wait for
[delegated agents](../../nicodeen/references/providers.md#delegated-agents) before recording or editing what they inspect.
A packet-only review inlines the diff and new files; above the 256 KiB packet
cap, split it by responsibility, and all parts together are the one review. If
the user asked for two providers, run
[two reviewers](../../nicodeen/references/providers.md#two-reviewers) once
on the whole change and merge both results before fixing; the rulings name both
models, and the host's model re-reviews the fixes.

Save the whole change as `{planning_dir}/implementation/code_review/whole-change.diff`:
the working tree within the target directory, staged new files included, from
`whole_change_review.start.commit`, which implement setup saved. A null commit
means the repository had none: diff from the empty tree. Without a saved start,
diff from the commit the work started on. If the start commit already contains
plan commits, such as sections another checkout committed, diff from the parent
of the earliest one and say so. `start.dirty` holds the `git status --porcelain`
lines from then, with paths from the repository root: leave out the paths
holding no file a section owns, and tell the reviewer which others held edits
before the work.

The target branch is the one the work will merge into, as fetched from its
remote, such as `origin/main`, never a feature branch's own remote copy; if
fetching fails, use its remote-tracking branch as last fetched, or the local
branch when it has no remote, and say so. If you merged, pulled or
rebased it in since setup and the start commit is an ancestor of its merge base
with `HEAD`, diff from that merge base instead, unless plan commits already
landed on the target. Otherwise keep the start commit and name the upstream
commits the diff includes. List new untracked files, which the diff omits; the
reviewer reads them whole. Without Git, give the reviewer the changed files whole.
Keep every review file, such as a packet or provider output, in that folder:
receipts ignore it, and a file saved elsewhere in the target stales them.
Name each saved review `NAME-review.md`, or `NAME-review.json` for a saved
`provider-review` result, such as `whole-change-review.md`: the review packet
lists each one with no findings record from `review-findings check`.

Then scan the same change for weakened checks, even when the review is skipped:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" integrity-scan --planning-dir "{planning_dir}" --target-dir "{target_dir}"
```

It flags skipped, focused, deleted or emptied tests, lost or loosened
assertions, new suppressions, and lowered coverage or raised timeout limits
since the work started: the commit the first `implement-setup` recorded, with
any edits already uncommitted then. On `integrity-no-base`, or once the branch
has merged or rebased onto newer upstream work, rerun with `--base` and the
commit the saved diff starts from; the scan saves it. A base other than setup's
adds a blocking `base-moved` flag, since the scan then skips part of the change.

Give the reviewer:

- the original request
- the plan contract with its `REQ-*` list
- the contracts of `deferred` sections, which no section review saw
- material deviations recorded with sections, and each contract amendment
  `whole_change_review.amendments` lists with its finding: an amendment can
  loosen a contract after the code exists, so name the request it must still meet
- each compatibility re-anchor `whole_change_review.reanchors` lists with its
  finding: it changes what the checks protect after work started and binds the
  contract as it stands, so ask whether the checks still protect what callers
  rely on and the contract still meets the request; both lists read each
  section's compatibility pair as well as progress, so a lost event hides neither
- the saved diff, the new-file list and any edits left out
- the checks run, with results
- the lessons `lessons select` returns with one `--touched` per changed file and
  the plan review's key words
- the integrity scan's flags
- the rules that `rules select --planning-dir "{planning_dir}" --target-dir "{target_dir}" --stage finish --words "{key words}"`
  selects with the plan review's key words, and its larger `--limit` if it
  raised one, asking one verdict per MUST or MUST NOT rule; raise the limit the
  same way while `omitted` lists a MUST rule
- a review focus you write: the section interactions and input classes no test exercises, named concretely

Withhold your own claims that the change is correct or complete.

## Fix once

Write `--result`, `--notes` and `--justify` values in your own words, free of
quotation marks, apostrophes, `$` and backticks.

1. Save the reviewer's report verbatim as
   `{planning_dir}/implementation/code_review/whole-change-review.md` (a saved
   provider-review JSON as is) and check that each finding cites its evidence:

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" review-findings check --report "{report}" --planning-dir "{planning_dir}" --target-dir "{target_dir}"
   ```

   Verify each finding `fix_loop` lists against source and contracts, as in
   section review. Mark each unsupported finding disputed as unsupported, with
   its reasons, and never fix it unless one fresh check confirms it:

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" review-findings confirm --report "{report}" --planning-dir "{planning_dir}" --target-dir "{target_dir}" --finding "{id}" --expect-failure "{expected product failure line}" -- {check argv}
   ```

   Predict the exact failure line before running the probe. Check `output_tail`
   against the finding. Setup errors, timeouts and unrelated failures confirm
   nothing. The latest run decides. If check refuses the
   review as `unparsed-report`, or a provider review that did not succeed, rule
   all its findings disputed as unsupported; after `capture-running`, check it
   again once the capture or other plan command running ends; after other
   refusals, save the review where and as the error says and check it again. A flagged loosening the reviewer rejects is a finding.
   Ordinary plans save every finding, marked confirmed or disputed with
   evidence, under the last section before fixing anything (with none, go to
   the rulings):

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-progress --planning-dir "{planning_dir}" --section "{section}" --stage review --notes 'Whole-change findings: {model}: {findings}'
   ```

2. Fix confirmed defects in one wave, never editing plan or section files:
   that stales their records and can fail admission. Under
   [team coordination](../../nicodeen/references/collaboration.md), expand
   your reservation before editing a file no section owns. If a verification
   allowance cannot cover one more full capture, fix nothing and defer them
   with that reason, unless the user extends it. For each behavioral defect,
   first add a check to the suite and record its failure under the section
   that owns the file, or the last section for a file no section owns:

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-progress --planning-dir "{planning_dir}" --section "{section}" --stage red --command "{test command}" --result "{observed failure}"
   ```

   Then fix the defect and rerun that check.
3. If anything changed, capture integration again. That receipt is the green
   evidence for every fix; postflight rejects a stale one. Meanwhile, give one
   fresh reviewer on the same model:
   - the original request and the contract
   - the findings
   - the diff of the fixes, naming fixed files no section owns
   - the rerun results
4. If the re-review or the capture shows that a fix broke something, wait for
   any running capture to end and the re-review to return, then revert that fix
   and its check, rule its finding deferred, and capture integration again. If a
   verification allowance cannot cover that capture, ask the user to extend it.

Start no further round. Other re-review findings are disputed or deferred,
never fixed.

## Rulings

Give each finding one ruling: fixed, disputed with evidence, or deferred with a
reason. Include deferrals that section records' notes keep, and name fixed files
no section owns.

After the fix wave, if any, run the rules check on the rules that cover the
change, even when this review was skipped: one verdict per selected MUST or MUST NOT rule, as
[plan review](../../plan/references/review.md) gives them, except that
`followed` quotes an added or removed line of the change, or, when the check
warns that it cannot read the change, a current line of a touched file. Start
from the reviewer's verdicts, if a review ran. Change a blocking verdict only
through a fix in the wave or the user's ruling: one you dispute is a disputed
finding and still blocks. Save the verdicts as
`{planning_dir}/implementation/code_review/rule-verdicts.json` and give the
check the same `--words` and `--limit` as `rules select`; it records them in
`rules.json` beside that file:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" rules check --planning-dir "{planning_dir}" --target-dir "{target_dir}" --stage finish --words "{key words}" --verdicts "{planning_dir}/implementation/code_review/rule-verdicts.json"
```

Report each warning, such as a skipped rule source, as a finding, and report
not checked, no rules apply and conforming apart; only `conforming` and `ruled`
mean each rule was checked. A `conflicting` or `requires_decision` verdict left
after the fix wave blocks until the user rules, or lets you fix it with one more
capture. Ask them, log their ruling in
`{planning_dir}/implementation/code_review/rule-decisions.md`, a
[decision log](../../nicodeen/references/elicitation.md#log) whose row is
`Decided by: user` and quotes their words, name its id in `ruling`, and check
again; a standing delegation or another agent's message never rules. The final
postflight's `rules` gate checks the recorded verdicts against the change it
then reads, and fails while a rule file or ADR holds text nicodeen could not read:
ask the user to fix each file its `unread` warnings name, as nicodeen never edits one.

After the fix wave's last capture, if any, save the rulings once under the last
section, with the reviewer's model as [model tiers](../../nicodeen/references/providers.md#model-tiers) records it:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-progress --planning-dir "{planning_dir}" --section "{section}" --stage review --notes 'Whole-change rulings: {model}: {rulings}'
```

- With no findings, the rulings are `No findings.`
- If the review did not run, write `Not reviewed: {reason}` in place of the model and rulings.
- Either way, add the deferrals that section records' notes keep.
- When `whole_change_review.deferred_sections` lists sections, start the
  rulings with `Reviewed: ` and each of them, comma-separated, such as
  `{model}: Reviewed: section-01-api, section-02-ui. No findings.` The final
  postflight's `whole-change-review` gate and the attestation count only that
  declaration, holding nothing but section IDs, in the latest rulings, and fail
  until rulings from a review that ran after the deferred records list each; a
  section named elsewhere, or under `Not reviewed`, stays uncovered.

Give each blocking flag you keep a reason before the final postflight:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" integrity-scan --planning-dir "{planning_dir}" --target-dir "{target_dir}" --justify "{id}" '{reason}'
```

The postflight's `test-integrity` gate fails while a blocking flag lacks one;
a reverted flag needs none. Report each justified flag and its reason with the
Finish summary.

Findings and rulings become `review` events in
`implementation/nicodeen-progress.json` (Forge-era plans: `forge-progress.json`). Report the rulings, and
each contract amendment and compatibility re-anchor with its finding, with the Finish summary.

A passing final postflight also records the [provenance map](../../../docs/intent-blame.md)
that `why` reads, and reports it under `provenance`; a map failure never fails Finish.

## Learn

Unless a [rules check](#rulings) ran after the last edit to the target, run one
first: the [lean route](../../nicodeen/references/lean-route.md) and a resumed
Finish can reach Learn without it. After the rulings, on every path,
including a skipped or finding-free review,
route what the run taught to the cheapest durable form that would have caught
it earlier. Consider each confirmed finding, reverted fix, lesson in the
debug record and surprise during implementation. Keep the regression test
for a confirmed defect. Look for a correction that covers the class of mistakes.
Reuse working checks.

1. Remove the invalid state or duplicate path through design or types when in
   scope. Check existing callers, including a nearby valid use.
2. Otherwise use an existing compiler, architecture, lint or static check.
   Name the supported replacement in the diagnostic. In both local and CI runs,
   rerun that check on a counterexample and an allowed control. If only
   behaviour distinguishes them, use the regression test.
   For a confirmed review finding, use [`prevention record`](../../../docs/prevention.md)
   to link the original failure and control when available. Confirm the
   intended assertion failed. An import or tool error proves nothing. Keep
   uncovered cases explicit. Use `prevention status` for repeated causes and
   `prevention ratchet` for existing debt. Keep judgement in the remaining forms.
3. one line in a standards file the repository already keeps, such as `AGENTS.md`,
   never an ADR or a rule file in `.actual/rules/` or `.nicodeen/rules/`
4. an entry in `{target_dir}/.nicodeen/lessons.md`, or in the Forge-era
   `.forge/lessons.md` when the target keeps its lessons in `.forge/`, as
   `lessons.md` or `lessons/`, for a lesson that applies across the project;
   one whose `paths` name an area goes in a file directly in that state
   folder's `lessons/` folder, never a subfolder,
   named for that area, such as `.nicodeen/lessons/jobs.md` for `jobs/**` or
   `.nicodeen/lessons/src-api.md` for `src/api/**`:

   ```markdown
   ## Retry jobs must be idempotent
   id: retry-idempotent
   level: MUST
   paths: jobs/**, !jobs/legacy/**
   applies_when: changing jobs/ or the retry queue
   retire_when: the queue deduplicates deliveries itself
   ```

   Write `paths` whenever a lesson concerns specific paths: globs relative to
   the target folder, `!` to exclude. Add `level` (MUST, MUST NOT, SHOULD or
   SHOULD NOT) with a unique `id` only when the lesson states a rule; without
   them it stays advisory. Keep these lines directly under the title. A new
   rule binds from the next run's check; after changing an existing lesson's
   `level` or `paths`, run the rules check again.

A deferred finding, a reverted fix, and every lesson once a verification
allowance cannot cover one more capture take only an entry: a check for an open
defect fails the suite. The first three forms change the target, so capture
integration again after them, then run the rules check again; the final
postflight rejects a stale receipt.
Receipts ignore the lessons file and the `*.md` files directly in `lessons/`,
so an entry needs no capture. Under
[team coordination](../../nicodeen/references/collaboration.md), expand
your reservation to each file Learn edits, the lessons files included.

Before adding, run `lessons select` once for the files the new lessons concern
and their key words to find overlapping entries. Retire each entry whose
`retire_when` holds, among those and the entries the plan noted, and merge
overlapping entries before adding: keep each file to 30 entries and 12,000
bytes. When one is full, move whole entries out of it: path-scoped ones to the
file for their area, then unscoped ones on one topic to a file named for it,
whose title and `applies_when` words select them. Keep project-wide lessons in
`lessons.md`, which older releases read. The store has no total cap. The final
postflight's `lessons` gate fails on a missing field, a malformed `id`, `level`
or `paths`, an `id` two entries share, or an exceeded cap. Report what you
added, moved and retired with the Finish summary.

Once the user accepts a supersession, retire the lesson it supersedes or add
`superseded_by:` directly under its title, naming what replaces it. Leave ADR
and rule files untouched, those project wrote in `.nicodeen/rules/` included:
name each one the user should update in the Finish summary.

## Review map

After Learn, build the [review map](review-map.md) once from the last
integration capture; never capture again for it. Build it again after a later
capture, and a resumed session builds it again before postflight: it is cheap,
and mutation results may have arrived since. When you write a PR body under
existing authorization, add the map's PR snippet. The map reports proof; it
never gates completion.

## Review packet

Compact plans only. After the review map, build the
[review packet](../../../docs/review-packet.md), and again whenever you build the
map again: one page for the person who approves the change, composed from saved
records without capturing.

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" review-packet --planning-dir "{planning_dir}" --target-dir "{target_dir}"
```

It refuses without a current integration receipt; capture again only when that
receipt is stale. Build it before the commit, so a committed planning folder
carries it and the attestation covers it, and link it from a PR body you write
under existing authorization. When the commit leaves the planning folder out,
give the user the packet's path instead; for a plan outside the target, first
build the packet again after that commit, which it then names. Removing a linked
worktree deletes a team plan prepared in it, packet included. User-test exhibits
it lists verify nothing; share them only through its opt-in `--bundle`.

## Attest

Compact plans below the target root only, where verifiers reread their records;
`attest-build` refuses one kept elsewhere. Once the final postflight succeeds and
the user has authorized commits, commit the change, then build and verify its
[attestation](../../../docs/attestations.md) and commit the statement it writes:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" attest-build --planning-dir "{planning_dir}" --target-dir "{target_dir}"
python3 "{plugin_root}/scripts/zagrosi_skills.py" attest-verify --target-dir "{target_dir}" --statement "{statement_path}"
```

Report build refusals by `error_code`; each names its next step. Never edit
records or statements to pass. After a base merge, capture integration again
without `--section`, commit changed records, then rebuild, verify and commit
the statement.

Delivering to a client: `python3 "{plugin_root}/scripts/zagrosi_skills.py" certificate build "{statement_path}" --target-dir "{target_dir}"` writes a [delivery certificate](../../../docs/attestations.md#delivery-certificates) beside the checkout to send, never commit.
