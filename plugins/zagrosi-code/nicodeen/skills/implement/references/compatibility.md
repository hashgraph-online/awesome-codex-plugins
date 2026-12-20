# Preserve existing behavior

For ordinary mutable workflows in either host, at every depth. The pinned
detached protocol is unchanged. Depth changes investigated risks, not whether
promised behavior receives real checks.

## Find consumers before editing

For a Python or TypeScript public name, inspect the current source and run
`impact --target-dir "{target_dir}" --file packages/lib/src/model.ts --symbol User`
with its repository-relative file and exported name. Repeat for other changed
exports. Follow the reported imports, re-exports and tests to the actual use
sites. Check uncertain matches against the project's import or build settings.
Ask a peer with a matching reservation to check their consumer before changing
shared behaviour. A reservation can be stale and grants no authority to edit.

The helper reads a snapshot without running project code. Python imports, aliases,
relative package imports, TypeScript type exports, workspace package metadata and
simple path mappings can reveal consumers. Inspect computed imports, generated
bindings, conditional exports, runtime resolution and external consumers yourself.
An empty list establishes no compatibility guarantee.

For example, removing a shared type may leave the library's own tests green.
Include the UI's import through the library index in the baseline and run its
type check on both revisions. Use the paths below to bind the confirmed callers,
their fixtures and checks. Keep the intentional break separate from behavior
that the baseline protects.

## Declare once

Read the original request, source, callers and tests. In the existing section
Contract, separate behavior to preserve from intended changes. Use `required`
for meaningful refactors or changes to existing interfaces, errors, ordering,
state and side effects. Reuse adequate tests; add characterization only for gaps.
For full compatibility, cover public names/signatures and re-exported types and
dependencies as well as results, errors and caller behavior. A plan, facade or
`__all__` cannot narrow that promise; internal non-use does not prove external
non-use. Tests must exercise contracts, not
private structure or the planned replacement.

Each new mutable section includes this heading and one fenced JSON object:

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

Paths are target-relative. Select affected source/caller dependencies and all
check helpers/fixtures needed to protect the stated behavior. Keep source and
check roots disjoint, including aliases and hard links. Regular files and
directories are supported; selected symlinks and special files are rejected.
Source paths must exist at activation; checks may be added afterward, before
baseline capture. Explicit ignored check directories are supported. Replace the
example with inspected facts.
For an intended file move, add an optional `source_moves` object to the same
declaration, for example `"source_moves":{"src/old.py":"src/new.py"}`. List
`src/old.py` in `source_paths`. Its digest is recorded at activation and the
destination must be absent through the baseline run. The candidate checks
the new regular file and requires the old path to be absent. Declare the
stable caller or facade separately when it also changes. Baseline and candidate
still execute the same command with byte-identical check inputs.

Recursive scans omit known generated/dependency directories (`.git`, `.venv`,
`venv`, `node_modules`, `__pycache__` and tool caches); explicitly selected regular
inputs remain bound. Environment and dependencies beyond declared inputs are not pinned.

Docs, formatting and isolated new behavior without an existing contract to
preserve can use `{"version": 1, "mode": "not_required", "reason": "Only corrects README links; no executable behavior changes."}`
in the same fenced block. Give the actual reason; this is not captured compatibility.
Ordinary verification still applies. Existing undeclared plans remain legacy and
cannot claim a captured before/after pair.

## Derive checks honestly

When delegation is available, have another agent derive missing preservation
checks from original source/callers before seeing replacement code, and wait for
its checks ([delegated agents](../../nicodeen/references/providers.md#delegated-agents))
before capturing the baseline or editing the source they protect. Record the
actual author and `check_provenance.source`: `existing`, `independent`, `writer`
or `external`. Use `independent` only for separately derived checks; reviewing
writer-authored checks or switching providers does not make them independent.
If delegation is unavailable, derive the checks yourself and say `writer`.
External reviews remain optional under existing authorization. Never add a
provider requirement, routine interview or reviewer quorum.

Choose only probes needed for changed or uncertain contracts:
- **Resources:** in an isolated fixture, fail an operation after allocation and
  before handoff; verify cleanup, complete relevant state and the original error.
  Replacing an entire helper can miss failures inside it.
- **Calls:** observe callback receiver/arguments, call order and input consumption;
  a test double must expose the behavior being preserved.
- **Boundaries:** compare full relevant metadata and inputs accepted by the
  original. Reusing the implementation's mask or conversion in an assertion can
  conceal the same bug.

For an uncertain, high-risk check, demonstrate that it rejects the suspected
mistake in an isolated scratch copy; never mutate user work or weaken checks to
manufacture evidence.

Authorship is an attestation. Capture binds the executed command, its outcome and
declared inputs. Review must establish that the command exercises those checks;
capture cannot prove independence, sufficient coverage or complete correctness.
Receipts are editable local records, not an authenticated or undeletable history.

## Capture and replay

Before source edits, activate the ready section with the usual `implement-setup`
arguments plus `--section "{section}"`. Without a selector, setup activates the
next section. Activation records original source once, including current user
changes. `status` and `next-section` only return actions; they do not activate it.
Until activation, `implement-verify --section` and `implement-progress` refuse a
required section with `section-not-activated`: a capture or progress event saved
first would be retained work, over which activation never records an origin.

Capture passing preservation checks before refactoring:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-verify --planning-dir "{planning_dir}" --target-dir "{target_dir}" --section "{section}" --stage baseline -- <command argv>
```

After the change, run the same command and unchanged checks with `--stage candidate`.
Keep checks, helpers, fixtures and their command unchanged across the pair; compare
asserted behavior, not incidental stdout or timing. The candidate source may change.
Select preservation tests explicitly; keep new feature tests separate so discovery
does not silently expand the replayed suite.
Required pairs are enforced at completion; a baseline alone cannot close work.
Capture ordinary feature checks and final integration using `implement-verify`
without `--stage`, as described in [Implement](../SKILL.md).

Repair failed preservation checks before completion. A bug fix has separate
red/green tests for intended changes; do not preserve the bug merely to match a
baseline. Retain pre-existing failures separately. If checks need correction,
establish a fresh baseline against the unchanged original source before retrying
the candidate. Never reset user work or rebaseline changed code to manufacture a
pass. Origin does not refresh automatically: when review changes the
Compatibility declaration, [re-anchor](#re-anchor-after-review) the pair, which
never hashes changed code. If a required receipt is missing but
section progress, review, verification or implementation evidence remains, setup,
status, record and new evidence for that section block with `origin-missing`; a
recorded section, whose completion record keeps its pair, still takes progress
notes. Restore the original compatibility receipt; keep the surviving records.
Evidence an older helper saved before activation leaves no receipt to restore:
keep it, and plan that section's remaining work anew.
If the original source is unavailable,
report the missing evidence; do not claim compatibility or substitute an attestation.
Retain original receipts and failed attempts; never delete or rewrite state to
clear a mismatch.

Use the existing section evidence, verification receipts and review. Summarize
protected contracts, actual outcomes and remaining gaps; add no parallel ledger.

## Amend after review

When review, or the user's ruling on a blocked or disputed section, changes the
design after activation, edit the contract to match, keep its Compatibility
declaration, and record the change with the finding:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-progress --planning-dir "{planning_dir}" --section "{section}" --stage amended --reason '{review finding}'
```

The amended plan must pass admission. The pair keeps its origin, baseline and
checks and appends the change to its `amendments`, so capture the candidate
again: one captured against the old contract no longer counts, and a recorded
section counts complete again only after that candidate and a new record.

Each amendment must change the contract, and `--reason` must name the finding
itself on one printable line, not a placeholder. Setup, capture and record
refuse a contract change no amendment records. The command's refusals change
nothing, and for a section with a pair each comes before the run waits for a
capture's lock, then again under it:

- `amendment-unneeded`: the pair already binds the contract; a section without a
  pair has no progress yet, or its last amendment, or else its first progress
  event, saw this contract; or a required section is not activated yet, and
  activation binds the contract as it stands.
- `amendment-refused`: a missing, blank, multi-line or placeholder finding; a
  section the plan does not list; an amended plan that fails admission; a
  contract edited during admission or while the run waited for the lock; a
  changed declaration, which needs a [re-anchor](#re-anchor-after-review); a
  malformed pair, or one lost while the run waited; or
  unreadable progress.
- `origin-missing`: the section lost its pair after saving work; restore the
  receipt, as above. Other codes every command gives, such as
  `ambiguous-progress`, stay as they are.
- `amendment-conflict`: progress and the pair disagree on a step. Restore
  whichever file was replaced or edited; nicodeen cannot tell which is right.
- `amendment-busy`, `amendment-unsaved`: nothing was recorded; rerun once the
  lock is free or the file can be written.
- `section-unproven`: the section is blocked or disputed; reopen it after the
  user's ruling.

The command saves the progress event first, then binds the pair. If a run stops
between the two (`amendment-unbound`), or the pair is restored from an older
copy, setup, capture, record and status refuse, and next-section names the
rerun, until `--stage amended` runs again. The rerun binds the saved step, which
keeps its finding, and needs `--reason` only if the contract changed again
since. If progress lost amendment events the pair keeps, the next run saves
them again from the pair, at the times it recorded and before any later event,
and names each one in its note. Evidence reads progress for this, so unreadable
progress stops it, naming the file.
Record and postflight check a recorded section's copied pair, not progress: if
a run stopped after saving its step and the contract was then restored, nothing
refuses until the section's next amendment, which binds that step first.

A section's contract includes its predecessors' section files; the plan's depth;
the index's project configuration and dependencies; the spec, plan, TDD,
decision and risk blocks that name a requirement it or a predecessor names, or
none (every block when none of them names one); the text its links point to;
and, in a team plan, the shared plan. Editing one changes the contract of each
such section, and each activated one records its own amendment. A section not
yet activated needs none: activation binds the contract as it stands. Ordinary
plans only.

## Re-anchor after review

When review, or the user's ruling, changes what a section must preserve after
activation, such as a source path callers also reach or a check that must join
the pair, edit the Compatibility declaration and re-anchor the pair with the
finding:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" implement-reanchor --planning-dir "{planning_dir}" --section "{section}" --reason '{review finding}'
```

A re-anchor binds the contract as it stands and records no amendment, so
record any other contract change from the same review as an
[amendment](#amend-after-review) first, with the old declaration in place,
then change the declaration and re-anchor.

A re-anchor never derives an origin from changed code. Source paths both
declarations keep carry their origin hashes, and the origin keeps its
`captured_at`; with the same source paths, the origin carries over verbatim. A
newly declared source path needs `--base <commit>` naming the commit that held
its original source: HEAD or an ancestor of it, authored and committed before
the origin's `captured_at`, whose blobs, in checkout form, reproduce every
source hash the pair's receipts recorded, dropped paths included. Its hash comes
from that commit, never from the working tree: Git writes the base's files in
one checkout from a temporary index, as
`git --attr-source=<base> checkout <base> -- <path>` would, with `.gitattributes`
read from the base commit and this repository's `info/attributes`,
`core.attributesFile`, line-ending settings and filters, and ignores replacement
objects and inherited repository variables; `--base` needs Git 2.41 or later,
for `--attr-source`. The checkout gets a minute for each file it writes, up to
ten minutes: a stuck filter fails within that, and so does a base whose filters
need longer. On Windows, a stuck filter can hold the call past that, as Python
waits for the pipes it still holds. Give the command a host timeout above ten
minutes, or run it in the background, so the host does not stop it first.
A commit written, amended or rebased later could hold the
section's own edits, so it proves nothing; neither does one dated in the same
second as the origin, since both times are whole seconds, nor one that holds a
path as a link or submodule. Commit dates are the committer's word: name the
commit activation started from. A dropped source path leaves the origin.

The superseded receipt stays byte for byte in
`verification/history/{section}-compatibility/`, named by its SHA-256. Its
baseline and candidate move to `prior_attempts`, as a capture moves them, and
the new pair has neither, so the section needs a fresh `--stage baseline` on
its original source, then a `--stage candidate` with the same command: a
re-anchor closes no work, and a recorded section must be recorded again. Its
old record stays superseded, since its pair holds other re-anchors than the live
pair, even once a later re-anchor restores the declaration it binds. With new
source paths, the base commit's copy of every source path is the original
source. The pair's `reanchors` keeps each re-anchor's finding, time, superseded
receipt, the declaration and amendments it replaced and the base; the pair's
own amendments restart from the contract the re-anchor bound. A live pair whose
superseded receipt left history, or changed there, is refused, and attest-build
and the review packet name the re-anchor and the path; that history is retained
work, as above, and the attestation statement digests it too. Status, the
section record, the attestation statement, the delivery certificate and the
review packet show each re-anchor with its finding and what it changed;
`whole_change_review.reanchors` lists them at Finish, from each section's live
pair as well as progress, so an event progress lost still shows.

To capture the fresh baseline without losing work, commit every uncommitted
change first, not only the section's, new files included, in a WIP commit made
after `git add -A --sparse`: the restore overwrites every tracked file under its
paths, whoever changed it, and `--sparse` takes in edits to files a sparse
checkout leaves out that the work tree holds again; never a bare `git stash`,
which leaves new files behind on a stack every checkout of the repository
shares. A commit is the user's to allow: if commits are not yours to
make, ask the user first, and if a hook refuses the commit, undo the save with
`git reset`, set any marks you cleared again, as below, and ask the user. Let
nothing edit under the paths until the work is back. In the target, restore the
original source with
`git --literal-pathspecs --attr-source=<base> checkout --no-overlay <base> -- <paths>`,
naming the declared source paths and each move destination the section has
created. `--attr-source` reads the base's `.gitattributes`, where a plain
checkout reads the work tree's and can miss the origin after an attribute
change; `--no-overlay` removes tracked files the base lacks, such as those the
section added under a declared folder or a move's destination, which a plain
checkout keeps; and `--literal-pathspecs` keeps a path such as
`app/[slug]/page.tsx` from matching other files. The restore needs Git 2.41 or
later too: with an older Git, leave out `--attr-source` only if no attributes
changed since that commit. Ignored files stay, and so do the folders holding
them: before the baseline, remove those the section created under the paths,
such as `__pycache__` in a package it added. Without `--base`, name the commit
activation started from; the baseline capture refuses any source but the origin.
After the baseline, even a refused one, bring the work back with
`git --literal-pathspecs checkout --no-overlay HEAD -- <paths>`, which writes it
in checkout form, with the section's attributes; undo the WIP commit with
`git reset HEAD~1`, which keeps every change, and never push it; then capture
the candidate.

Git leaves out of a commit the changes to files it marks assume-unchanged or
skip-worktree: before the save, clear those marks under the paths, with one
`git update-index --no-assume-unchanged` or `--no-skip-worktree` call for each
flag, and set them again after the reset, which rebuilds those entries, on the
files HEAD holds; the reset leaves files HEAD lacks untracked, where no mark
holds. Leave the marks a sparse checkout set on files the work tree lacks: a
commit would delete them. A checkout writes such a file wherever its commit
holds another version, so after the restore, and again after the reset, run
`git sparse-checkout reapply` before you set any marks again; where no sparse
checkout is on, set the skip-worktree marks on those files again and delete
those the checkout wrote. The command's `next_action` names these commands with
the target, paths and marked files filled in, and the base when `--base` proved
one.

Setup, capture and record refuse a changed declaration with
`declaration-changed`, and an amendment with `amendment-refused`; each names the
command, and status gives the stage `reanchor`. The command's refusals change
nothing; it checks everything before it waits for a capture's lock, then the
pair, declaration and contract again under it:

- `reanchor-unneeded`: the declaration is unchanged; a contract-only change is
  an amendment.
- `reanchor-refused`: a missing, blank, multi-line or placeholder finding; a
  section the plan does not list; a declaration that is no longer required; a
  new source path without `--base`, or `--base` with none; a base that is not a
  commit, not HEAD or its ancestor, not dated before the origin, missing a path,
  holding a link or submodule, or not reproducing a recorded hash, or that Git
  cannot read, with Git's own error; a plan that fails admission; a malformed
  pair or history; or a pair, declaration or contract changed while the run
  waited for the lock.
- `amendment-conflict`: progress and the pair disagree on an amendment; restore
  whichever file was replaced or edited.
- `origin-missing`, `section-not-activated`, `section-unproven`: as for
  amendments.
- `reanchor-busy`, `reanchor-unsaved`: rerun once the lock is free or the files
  can be written.

The command archives the receipt, then writes the pair, then saves the
`reanchored` progress event. If progress lacks the event of a re-anchor or
amendment the pair keeps, the next re-anchor or amendment run saves it again
where it happened, with the pair's finding and time, and names it in its note;
a re-anchor also keeps in its entry any amendment a stopped run left unbound.
Ordinary plans only.
