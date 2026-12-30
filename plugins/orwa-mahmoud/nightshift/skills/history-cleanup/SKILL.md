---
name: history-cleanup
description: Show what takes room in the project's Nightshift history and, on the owner's yes, remove its raw data (what programs printed, event logs, screenshots) after an offered copy; written records stay unless the owner asks to condense them into a short summary and detail files.
license: MIT
metadata:
  internal: true
---

Clean up the history of the host-opened project. What takes room is almost always raw data: what the
agents' programs printed, event logs, screenshots and what checks printed. The written records
(receipts, lists, decisions, shift logs) are small and are what a person reads back. So offer the raw data
first, the biggest first, and leave the written records alone unless the owner asks to condense or
delete them too. The same preview offers the archive folders an interrupted start left behind, which hold
settings and usage readings and no record of work.

Resolve the installed plugin root to an absolute `$NIGHTSHIFT_PLUGIN_ROOT` as that skill says, and run
every command through `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; `ns bind` prints the resolved workspace
and `NS`.

## Raw data first

1. **Show what takes room.** Run `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" retain-history --raw`. It changes
   nothing. Give the owner its "What takes room" list in plain words, the biggest first, then the biggest
   candidates with the shift each belongs to and its size.
2. **Say what can come back, before anything goes.** Each candidate's "can come back" line is the truth:
   from a copy that was checked, by hand from a commit, or not at all. Never call Git an undo: most raw
   data was never committed. Name the receipts that link to a screenshot that would go, and say that a
   shift whose event log goes can no longer be replayed.
3. **Offer a copy outside the workspace.** Ask for a folder outside the project, and say that the copy is
   written and read back whole before anything is removed.
4. **Ask, and wait:** all, some (named), or none. Silence or an unclear answer is none.
5. **Remove exactly what was approved,** with the apply line the preview printed and one
   `--approve FINGERPRINT:PATH` for each approved candidate, and `--export <folder>` when the owner wants
   the copy. Nothing is removed when the copy is not whole, and nothing while a shift is armed. Run again,
   the command says what is already gone.

Report the space freed, what stayed and why, and where the copy is, with
`ns retain-history --restore <archive>`, which brings it back. Stop here unless the owner asked for the
written records too.

## The written records — only when the owner asks

When the owner asks to condense, summarize or delete the records themselves, organize them exactly as
Organize History does, then delete the originals whose facts now live in its two layers, on the owner's
yes, and record each deletion. Read `$NIGHTSHIFT_PLUGIN_ROOT/skills/organize-history/SKILL.md` in full,
and follow it to the end of its Write section (and its Later reviews section on a later review). Its two
layers, `Covers:` and `Removed:` lines are the ones this skill reads and keeps. So are its rules: what
`ns history-rules` prints, the extra ones included, and nothing else says what the condensed history
keeps. None of them approves a deletion.

The owner may ask for everything Organize History takes, and:

- **Whether to ask before deleting.** By default the review proposes what can go and waits for the
  owner's answer. When the owner asks to apply it directly ("apply directly", "apply direct", "don't
  ask, just delete", or `--apply-direct` written after the command), that is the yes in advance for
  the originals this review condenses: delete them without proposing first, under the same rules
  below, and report what went.

## Delete what was condensed — only on the owner's yes

Once the two layers are written, propose the originals that can go. List each one by path with
one line: why it can go, and where its useful facts now live (`history/<subject>.md`, or "nothing
in it still applies"). Never propose a record of a live shift, an open decision, a
snag with no disposition, or a record the review did not read. Never propose a filed shift, or a record
in it, while its delivery summary leaves out an item the shift completed: complete the summary first, or
keep the shift and name the missing items in the report. `ns retain-history` refuses such a shift too.

Before asking, say of each proposed record whether it can come back. For a whole shift folder, the
"can come back" line of `ns retain-history --condensed` says it. For a single file, a commit holds it only
when `git -C <its folder> log -1 --format=%h -- <file>` prints one and `git -C <its folder> status
--porcelain -- <file>` prints nothing; anything else is gone for good once deleted. Offer a copy outside
the workspace first either way: `--export <folder>` for shift folders, a plain copy compared with the
original for single files.

Then ask the owner, and wait: all, some (named), or none. Silence or an unclear answer is none.
When the owner asked to apply directly, skip the question: every record you would have proposed is
approved, and the report lists each deleted path with whether it can come back, and from where. An unattended
run deletes only when its order says to apply directly; otherwise it writes the proposal into the
report and stops there.

Delete exactly the approved paths and nothing else, and only while no shift is armed in this
workspace. Where the owner approved a whole shift folder, run `ns retain-history --condensed` first: for each
approved folder its preview lists as a candidate, `ns retain-history --condensed --apply` with that folder's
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

Report as Organize History says, the `Rules used:` line included, and name each deleted path and the
`Removed:` line that records it.
