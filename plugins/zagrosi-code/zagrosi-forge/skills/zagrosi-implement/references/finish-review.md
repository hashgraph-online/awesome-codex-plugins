# Whole-change review

Ordinary plans only; state-first and detached runs keep their own rules.
Section reviews cannot see how sections interact. Once the integration receipt
is current, and before the final postflight, review the whole change once.
Skip it for a plan with one section whose fresh-context review saw the final
diff, and save `Not reviewed: one section, reviewed fresh` as its rulings.

Where the host supports fresh-context subagents, use
[same-host review](../../zagrosi-forge/references/providers.md#same-host-review);
otherwise use its fallback. If the host lets you choose the subagent's model,
choose its most capable one. In Claude Code, run
[delegated agents](../../zagrosi-forge/references/providers.md#delegated-agents) in the foreground when offered.

Save the whole change as `{planning_dir}/implementation/code_review/whole-change.diff`:
the working tree, staged new files included, from the commit the work started on
(on a branch, its merge base). If the branch holds earlier work outside this
plan, diff from where that work ended.
Leave out edits that predate the work. List new untracked files, which the diff
omits; the reviewer reads them whole. Keep every review file, such as a packet
or provider output, in that folder: receipts ignore it, and a file saved
elsewhere in the target stales them.

Give the reviewer:

- the original request
- the plan contract with its `REQ-*` list
- material deviations recorded with sections
- the saved diff, the new-file list and any edits left out
- the checks run, with results
- a review focus you write: the section interactions and input classes no test exercises, named concretely

Withhold your own claims that the change is correct or complete.

## Fix once

Write `--result` and `--notes` values in your own words, free of quotation
marks, apostrophes, `$` and backticks.

1. Verify each finding against source and contracts, as in section review.
2. Fix confirmed defects in one wave. A fix in a file no section owns first adds
   it to the owned files of the section it fits, or the last section, which is
   then recorded again. For each behavioral defect, first add a check to the
   suite and record its failure under the section that owns the file:

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-progress --planning-dir "{planning_dir}" --section "{section}" --stage red --command "{test command}" --result "{observed failure}"
   ```

   Then fix the defect and rerun that check.
3. If anything changed, capture integration again. That receipt is the green
   evidence for every fix; postflight rejects a stale one. Meanwhile, give one
   fresh reviewer on the same model:
   - the original request and the contract
   - the findings
   - the diff of the fixes
   - the rerun results
4. If the re-review or the capture shows that a fix broke something, revert that
   fix and its check, rule its finding deferred, and capture integration again.

Start no further round. Other re-review findings are disputed or deferred,
never fixed.

## Rulings

Give each finding one ruling: fixed, disputed with evidence, or deferred with a
reason. Include deferrals that section records' notes keep.

After the last capture, save the rulings once under the last section, with the
reviewer's model (the one you selected, or the host default):

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-progress --planning-dir "{planning_dir}" --section "{section}" --stage review --notes 'Whole-change rulings: {model}: {rulings}'
```

- With no findings, the rulings are `No findings.`
- If the review did not run, write `Not reviewed: {reason}` in place of the model and rulings.

The rulings become a `review` event in `implementation/forge-progress.json`.
Rulings newer than the integration receipt, whose `completed_at` is in
`implementation/verification/integration.json`, mean the review is done: a
resumed session goes straight to postflight. Report the rulings with the Finish
summary.
