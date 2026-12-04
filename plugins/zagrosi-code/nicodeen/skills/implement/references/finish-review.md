# Whole-change review

Ordinary plans only; state-first and detached runs keep their own rules.
[Direct](direct.md) follows this review but saves the diff and rulings with its own stages.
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
- material deviations recorded with sections
- the saved diff, the new-file list and any edits left out
- the checks run, with results
- the integrity scan's flags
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
   python3 "{plugin_root}/scripts/zagrosi_skills.py" review-findings confirm --report "{report}" --planning-dir "{planning_dir}" --target-dir "{target_dir}" --finding "{id}" -- {check argv}
   ```

   Read its `output_tail`: a check that failed for another reason confirms
   nothing, and the latest check for a finding decides. If check refuses the
   review as `unparsed-report`, or a provider review that did not succeed, rule
   all its findings disputed as unsupported; after other refusals, save the
   review where and as the error says and check it again. A flagged loosening the reviewer rejects is a finding.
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
`implementation/nicodeen-progress.json` (Forge-era plans: `forge-progress.json`). Report the rulings with the Finish summary.

A passing final postflight also records the [provenance map](../../../docs/intent-blame.md)
that `why` reads, and reports it under `provenance`; a map failure never fails Finish.

## Learn

After the rulings, on every path, including a skipped or finding-free review,
route what the run taught to the cheapest durable form that would have caught
it earlier: each confirmed finding, each fix the wave reverted, each lesson in
this plan's debug record, and each surprise while building, such as a check that
failed for an unexpected reason or an assumption the source contradicted. Skip
what an existing check already catches. Take the first form that fits:

1. a regression test; a fixed finding's red check usually is one already
2. a rule in a lint or static check the repository already runs; rerun that check
3. one line in a standards file the repository already keeps, such as `AGENTS.md`
4. an entry in `{target_dir}/.nicodeen/lessons.md`, or in the Forge-era
   `.forge/lessons.md` when the target already keeps one:

   ```markdown
   ## Retry jobs must be idempotent
   applies_when: changing jobs/ or the retry queue
   retire_when: the queue deduplicates deliveries itself
   ```

A deferred finding, a reverted fix, and every lesson once a verification
allowance cannot cover one more capture take only an entry: a check for an open
defect fails the suite. The first three forms change the target, so capture
integration again after them; the final postflight rejects a stale receipt.
Receipts ignore the lessons file, so an entry needs no capture. Under
[team coordination](../../nicodeen/references/collaboration.md), expand
your reservation to each file Learn edits, the lessons file included.

Retire each entry whose `retire_when` holds, and merge overlapping entries
before adding: keep the file to 30 entries and 12,000 bytes. The final
postflight's `lessons` gate fails on a missing field or an exceeded cap.
Report what you added and retired with the Finish summary.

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
under existing authorization. User-test exhibits it lists verify nothing; share
them only through its opt-in `--bundle`.

## Attest

Compact plans only. Once the final postflight succeeds and the user has
authorized commits, commit the change, then build and verify its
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
