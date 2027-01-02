# Intent blame

`why` answers "why is this line here?" for code nicodeen wrote: the section behind it, its requirements,
decisions, red and green checks, receipt, tests and rulings. Ask for a requirement to see the lines and tests
behind it.

```sh
python3 scripts/zagrosi_skills.py why src/app.py:42
python3 scripts/zagrosi_skills.py why REQ-12 --planning-dir plans/import
python3 scripts/zagrosi_skills.py --pretty why src/app.py:42
```

It reads every map Git doesn't ignore. Name planning directories kept elsewhere, such as a team plan's under
`.git/forge-plans`, with `--planning-dir`, once per plan. `--target-dir` picks another repository. `warnings`
names each folder closed to you, which `why` could not search.

## Read the answer

| Answer | Meaning |
|---|---|
| `exact` | The line is unchanged in its recorded file |
| `moved` | It is unchanged in another file, and the recorded one lost it |
| `edited` | It replaced a recorded line between surviving neighbours |
| `deleted` | The source brief no longer declares the requirement; its lines are still listed |
| `ambiguous` | Several plans use the requirement ID: pass `--planning-dir` |
| `not-in-history` | The recorded commit is gone from the current history |
| `no nicodeen provenance` | No map holds the line. Plain `git blame` follows, or `untracked file` or `not committed yet` |

Confidence, `high`, `medium` or `low`, adds up what supports a match: neighbouring lines or one long line, the
whole block, the recorded context on each side, and the recorded file. An edit is `medium` at most.

Answers survive squash merges, rebases and cherry-picks, since `why` compares line digests, not commits. Of two
copies, the one whose recorded context surrounds it wins. The search covers at most 2,000 files and 64 MiB, and
warns when it stops early.

## The provenance map

A final `postflight --phase implement` with every section recorded writes `implementation/provenance.json`,
reported under `provenance`; a failure there never fails Finish. For each section it holds the changes since the
work's base: lines from its commit (`commit`, or `shared-commit` for several sections), else uncommitted lines
and other commits in files it owns (`ownership`, or `shared-ownership`). Lines merged in from the default branch
belong to no section.

It stores code only as digests, which anyone with the code can match, but holds requirement summaries, decision
text and file paths in plain text. Share a map only where you would share the code. Planning records, binary
files, links and files over 2 MiB are never mapped, and files Git can't blame are listed under `skipped`.

To record or replace a map for a finished plan, such as one from an earlier release, run:

```sh
python3 scripts/zagrosi_skills.py provenance-record --planning-dir plans/import --base main
```

`--base` takes any revision, or `root` for every commit. After a rebase or squash that rewrote the recorded
commits, Finish keeps the old map.

## Attest a map

`digest` is the SHA-256 of the map's canonical JSON, without `digest` and `recorded_at`: sorted keys, `,` and
`:` separators, UTF-8 without ASCII escaping. The same code and records give the same digest, so an attestation
can sign it. `why` reports a map as `consistent` or `modified`; only a signature shows who made it.

## Limits

- The map holds the lines present at Finish, so a later section that replaced code owns it. Blank, inserted and
  deleted lines have no provenance.
- Direct, state-first and detached plans record no map.
- Work from another branch counts as the plan's own until `integrity-scan --base` moves the base past it. A
  teammate's commits on the same branch count for the sections that own their files, and Finish warns when it
  leaves commits out.
- Commit renames before Finish: an uncommitted one looks like a new file. A block split into small parts isn't
  followed.
- On a case-insensitive file system, use the repository's spelling of a path.
