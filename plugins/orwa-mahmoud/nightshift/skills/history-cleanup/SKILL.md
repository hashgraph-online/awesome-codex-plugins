---
name: history-cleanup
description: Condense the project's Nightshift history into a short summary and detail files that keep every decision, rejection and open question still in force, then delete the condensed originals on the owner's yes and record each deleted path and where its facts now live.
license: MIT
metadata:
  internal: true
---

Clean up the history of the host-opened project: organize it exactly as Organize History does,
then delete the originals whose facts now live in the two layers, on the owner's yes, and record
each deletion. Organizing is one procedure, Organize History's; this skill adds only the deletion.

Resolve the installed plugin root to an absolute `$NIGHTSHIFT_PLUGIN_ROOT` as that skill says, and run
every command through `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; `ns bind` prints the resolved workspace
and `NS`. Read `$NIGHTSHIFT_PLUGIN_ROOT/skills/organize-history/SKILL.md` in full, and follow it to the end of its
Write section (and its Later reviews section on a later review). Its two layers, `Covers:` and
`Removed:` lines are the ones this skill reads and keeps.


## What the owner asks for

Everything Organize History takes, and:

- **Whether to ask before deleting.** By default the review proposes what can go and waits for the
  owner's answer. When the owner asks to apply it directly ("apply directly", "apply direct", "don't
  ask, just delete", or `--apply-direct` written after the command), that is the yes in advance for
  the originals this review condenses: delete them without proposing first, under the same rules
  below, and report what went.

## Delete what was condensed — only on the owner's yes

Once the two layers are written, propose the originals that can go. List each one by path with
one line: why it can go, and where its useful facts now live (`history/<subject>.md`, or "nothing
in it still applies"). Never propose a record of a live run, an open decision, a
snag with no disposition, or a record the review did not read.

Before asking, check whether each proposed record is tracked in Git (`git -C <its folder> ls-files
--error-unmatch <file>`, in the project repository or the receipts repository `ns path receipts-repo`).
When it is, say that Git's history is the undo. When it is not, say plainly that deleting it cannot
be undone.

Then ask the owner, and wait: all, some (named), or none. Silence or an unclear answer is none.
When the owner asked to apply directly, skip the question: every record you would have proposed is
approved, and the report lists each deleted path with whether Git can bring it back. An unattended
run deletes only when its order says to apply directly; otherwise it writes the proposal into the
report and stops there.

Delete exactly the approved paths and nothing else, and only while no shift is armed in this
workspace. Where the owner approved a whole shift folder, run `ns retain-history` first: for each
approved folder its preview lists as a candidate, `ns retain-history --apply` with that folder's
`--approve` value deletes it and records it; delete each other approved path by name. Never delete by pattern or loop over a listing; name each path.

Then record the removal, and repoint every mention of a deleted path.

On the `Removed:` line under each subject's `Covers:` line, note the date and each deleted path
whose facts now live in that subject, and where they live. A path whose facts were split is listed
on each of those subjects. Replace `none` with the first record. Add later records to the same
line, newest first.

Then repoint every mention of a deleted path, a markdown link and the path written as plain text,
in the index, the detail files and the records that remain. Leave the path on a `Removed:` line:
that line is the record of the deletion. Also leave it where it only names a folder the review
read or a filed shift: the section `Covers:` line, a subject's `Covers:` line, and a per-shift
entry's heading, its `evidence:` line when that line names the filed folder, and its `earlier:`
links to other filed folders. A path inside that folder, written anywhere else, is a mention.

- in the index or a remaining record, point the mention at the detail file that now holds the facts;
- in a detail file, replace the mention with the source's name as plain text and `(deleted <date>)`.

Search the index, the detail files and the records that remain for each deleted path, written
relative to the archive root, not as a bare file name other records share. It may appear
only on a `Removed:` line, a `Covers:` line, or those identifying lines of a per-shift entry.
Anywhere else — a link, or the path written as plain text — is still a mention: repoint it and
search again. No reference may remain that would send a reader to open the deleted path. Report
what was deleted, what was kept, every mention changed, and that the removal is on the `Removed:`
line.

## Report

Report as Organize History says, and name each deleted path and the `Removed:` line that records
it.
