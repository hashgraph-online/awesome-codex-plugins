# Preserve existing behavior

For ordinary mutable workflows in every host and at every depth. The pinned detached protocol keeps its own.

## Find consumers before editing

For a Python or TypeScript public name, run
`impact --target-dir "{target_dir}" --file packages/lib/src/model.ts --symbol User` with its repository-relative
file and exported name, and repeat for each changed export. Follow the imports, re-exports and tests to the real
use sites. It reads a snapshot without running code, so inspect computed imports, generated bindings,
conditional exports, runtime resolution and external consumers yourself. An empty list proves nothing.

Removing a shared type can leave the library's own tests green: include the UI's import through the library
index in the baseline and type-check both revisions. Ask a peer whose reservation covers a consumer before you
change shared behaviour.

## Declare once

Read the original request, source, callers and tests. In the section Contract, separate behavior to preserve
from intended changes. Use `required` for a meaningful refactor or a change to an existing interface, error,
ordering, state or side effect. Reuse adequate tests and add characterization only for gaps. Tests exercise
contracts, not private structure or the planned replacement. Full compatibility covers public names, signatures,
re-exported types and dependencies as well as results and errors: no plan, facade or `__all__` narrows it, and
internal non-use proves nothing about external use.

Each new mutable section has this heading and one fenced JSON object, filled with inspected facts:

## Compatibility

```json
{
  "version": 1,
  "mode": "required",
  "source_paths": ["src/labels.py"],
  "check_paths": ["tests/test_labels_compatibility.py"],
  "check_provenance": {"source": "existing", "author": "Repository maintainers"}
}
```

- Paths are target-relative regular files or folders, never symlinks. `source_paths` holds the affected source
  and callers and must exist at activation; `check_paths` holds every check, helper and fixture. Those files may
  be created until the baseline, but a changed list needs a re-anchor. Keep the two apart, hard links included.
- For a file move, add `"source_moves":{"src/old.py":"src/new.py"}` and list `src/old.py` in `source_paths`. The
  destination must be absent through the baseline, and the old path absent in the candidate.
- Scans skip `.git`, `.venv`, `venv`, `node_modules`, `__pycache__` and tool caches unless you select a file in
  them. Environment and dependencies aren't pinned.
- Docs, formatting and new behavior without an existing contract give the real reason in
  `{"version": 1, "mode": "not_required", "reason": "Only corrects README links; no executable behavior changes."}`

## Derive checks honestly

When delegation is available, have another agent derive missing preservation checks from original source and
callers before it sees replacement code, and wait for its checks
([delegated agents](../../nicodeen/references/providers.md#delegated-agents)) before capturing the baseline or
editing the source they protect. Record the author and `check_provenance.source`: `existing`, `independent`
(only for separately derived checks), `writer` or `external`. If delegation is unavailable, derive the checks
yourself and say `writer`.

Probe only changed or uncertain contracts:

- **Resources:** fail an operation after allocation and before handoff; verify cleanup, state and the original
  error.
- **Calls:** observe callback arguments, call order and input consumption.
- **Boundaries:** compare full metadata and accepted inputs. Reusing the implementation's own mask or conversion
  can hide the bug.

For an uncertain, high-risk check, show in a scratch copy that it rejects the suspected mistake. Never mutate
user work or weaken a check to make evidence. Capture binds the command, outcome and declared inputs; review
must establish that the command exercises the checks.

## Capture and replay

Before source edits, activate the ready section with the usual `implement-setup` arguments plus
`--section "{section}"`. Activation records the original source once, current user changes included. Until then,
`implement-verify --section` and `implement-progress` refuse a required section with `section-not-activated`.

Capture passing preservation checks before refactoring:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-verify --planning-dir "{planning_dir}" --target-dir "{target_dir}" --section "{section}" --stage baseline -- <command argv>
```

After the change, run the same command and unchanged checks with `--stage candidate`. Select preservation tests
explicitly, apart from new feature tests. Completion needs the pair, plus the ordinary checks and final
integration captured without `--stage`, as in [Implement](../SKILL.md).

- Repair failed preservation checks before completion. A bug fix has its own red and green tests; never preserve
  the bug to match a baseline. Report failures that predate the change apart.
- If a check needs correction, capture a fresh baseline on the unchanged original source. Never reset user work
  or rebaseline changed code.
- Origin does not refresh automatically: when review changes the Compatibility declaration,
  [re-anchor](#re-anchor-after-review) the pair, which never hashes changed code.
- `origin-missing` means the receipt is gone while work remains: restore it and keep the other records. Without
  the original source, report the missing evidence and claim no compatibility. If an older helper saved the
  evidence before activation, plan the section's remaining work anew.

Receipts are editable local records. Never delete or rewrite state to clear a mismatch.

## Amend after review

When review, or the user's ruling on a blocked or disputed section, changes the design after activation, edit
the contract, keep its Compatibility declaration, and record the change with the finding:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-progress --planning-dir "{planning_dir}" --section "{section}" --stage amended --reason '{review finding}'
```

The pair keeps its origin, baseline and checks and lists the change in `amendments`. Capture the candidate
again, and record a recorded section again. `--reason` names the finding itself on one line. Setup, capture and
record refuse a contract change no amendment records.

A section's contract includes its predecessors' section files, the plan's depth, the index's configuration and
dependencies, the spec, plan, TDD, decision and risk blocks that name its or a predecessor's requirement, or
none, the text its links point to and, in a team plan, the shared plan. Editing one changes every such section,
and each activated one records its own amendment.

| Refusal | Meaning |
|---|---|
| `amendment-unneeded` | The contract is already bound, or the section isn't activated yet, which binds it as it stands |
| `amendment-refused` | A bad finding, an unknown section, a plan that fails admission, a contract edited meanwhile, a malformed pair or unreadable progress, or a changed declaration, which needs a [re-anchor](#re-anchor-after-review) |
| `amendment-conflict` | Progress and the pair disagree: restore whichever file was replaced or edited |
| `ambiguous-progress` | Two progress files exist: keep the one with this run's events |
| `amendment-busy`, `amendment-unsaved` | Nothing was recorded: rerun once the lock is free or the file can be written |
| `amendment-unbound` | A run stopped halfway: run `--stage amended` again; `--reason` is needed only for a further change |
| `section-unproven` | The section is blocked or disputed: reopen it after the user's ruling |

Ordinary plans only.

## Re-anchor after review

When review, or the user's ruling, changes what a section must preserve after activation, such as a source path
callers also reach or a check that must join the pair, edit the Compatibility declaration and re-anchor the pair
with the finding:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-reanchor --planning-dir "{planning_dir}" --section "{section}" --reason '{review finding}'
```

It binds the contract as it stands and records no amendment, so record any other contract change as an
[amendment](#amend-after-review) first, with the old declaration in place.

- Paths both declarations keep carry their origin hashes. A dropped one leaves the origin.
- A new source path needs `--base <commit>`: HEAD or an ancestor, authored and committed before the origin's
  `captured_at`, whose files reproduce every source hash the pair recorded, dropped paths included. Its hash
  comes from that commit, never from the working tree. Name the commit activation started from. A commit from
  the same second, one amended or rebased after activation, or one that holds the path as a link or submodule
  proves nothing.
- `--base` needs Git 2.41 or later. Give the command a host timeout above ten minutes, or run it in the
  background: a checkout filter gets a minute per file, up to ten. On Windows, a stuck one can hold it longer.

The superseded receipt stays in `verification/history/{section}-compatibility/`, and its baseline and candidate
move to `prior_attempts`: a re-anchor closes no work. Capture a fresh `--stage baseline` on the original source,
then a `--stage candidate` and the section's ordinary check, and record a recorded section again. `reanchors`
keeps each finding, time, replaced declaration and base. A pair whose superseded receipt left history is
refused.

### Capture the fresh baseline without losing work

`next_action` names these commands with the target, paths and marked files filled in. Let nothing edit under the
paths meanwhile.

1. In a WIP commit, commit every uncommitted change, new files included, after `git add -A --sparse`; never a
   bare `git stash`, which leaves new files behind on a shared stack. If commits are not yours to make, ask the
   user first, and if a hook refuses the commit, undo the save with `git reset` and ask the user.
2. Restore the original source with
   `git --literal-pathspecs --attr-source=<base> checkout --no-overlay <base> -- <paths>`, naming the declared
   source paths and each move destination the section has created. It needs Git 2.41 or later too: with an older
   Git, leave out `--attr-source` only if no attributes changed since that commit. Without `--base`, name the
   commit activation started from. Ignored files stay, and so do the folders holding them: delete what the
   section created, such as an added package folder that still holds `__pycache__`.
3. Capture the baseline.
4. Even after a refused one, bring the work back with
   `git --literal-pathspecs checkout --no-overlay HEAD -- <paths>`, undo the WIP commit with `git reset HEAD~1`,
   and never push it. Then capture the candidate.

Git leaves files marked assume-unchanged or skip-worktree out of a commit. Before the save, clear those marks
under the paths with `git update-index --no-assume-unchanged` and `--no-skip-worktree`, one call each, and set
them again after the reset, except on files HEAD lacks. Leave the marks a sparse checkout set on files the work
tree lacks, and run `git sparse-checkout reapply` after the restore and again after the reset. Where no sparse
checkout is on, set the skip-worktree marks on those files again and delete those the checkout wrote.

### Refusals

Setup, capture and record refuse a changed declaration with `declaration-changed`; `status` gives the stage
`reanchor`.

| Refusal | Meaning |
|---|---|
| `reanchor-unneeded` | The declaration is unchanged: a contract-only change is an amendment |
| `reanchor-refused` | A bad finding, an unknown section, a declaration no longer required, a new source path without `--base` or a base with none, a base that doesn't qualify, a plan that fails admission, a malformed pair or history, or something changed while the run waited |
| `amendment-conflict`, `origin-missing`, `section-not-activated`, `section-unproven` | As above |
| `reanchor-busy`, `reanchor-unsaved` | Rerun once the lock is free or the files can be written |

`status`, the section record, the attestation, the certificate and the review packet show each re-anchor, and
`whole_change_review.reanchors` lists them at Finish. If progress lacks an event the pair keeps, the next run
saves it again.
