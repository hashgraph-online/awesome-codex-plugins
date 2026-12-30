# Human review packet

One page for the person who approves a nicodeen change: what the run checked, what it could not, and where to
look first. `review-packet` composes it from saved records with no model call and no network. It needs a compact
plan; state-first runs keep their checks in `status.json`. `{plugin_root}` is the installed plugin folder.

## Build it

Finish builds it after the review map and before the commit that holds both:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" review-packet --planning-dir planning/feature --target-dir .
```

It writes `review-packet.md` beside `review-map.md` in `planning/feature/implementation/code_review/`.

| Refusal | Cause |
|---|---|
| `missing-plan` | The folder holds neither `sections/index.md` nor `status.json` |
| `no-integration`, `failed-integration`, `stale-integration` | No current passing integration run: capture it again |
| `state-first`, `unsupported-plan` | Not a complete compact plan |
| `external-plan-file` | [A plan folder or file it must not read](#plans-kept-outside-the-target) |
| `invalid-record` | A record it cannot read, named in the error |
| `plan-busy` | A capture or check held the plan's lock for 60 seconds; build again once it ends |

After the product direction, the page shows:

- **Needs human eyes**, most doubtful first: unproven and weak lines of the review map's top five hotspots, or a
  map that is missing, stale or without coverage; findings that are unsupported or confirmed, and reviews not
  checked; integrity flags with their justification; manual evidence; sections without a valid record or a
  captured failing run, with any waiver; compatibility re-anchors and contract amendments; runtime exhibits; and
  the whole-change rulings.
- **Machines verified**, from records that still hold: the integration run and source digest, sections with a
  captured pass and an earlier failing run, journeys, the review map score, mutants, the integrity scan and
  findings by status.
- **Requirements**: each with its sections, files, proven, weak and unproven lines, passing and failing runs,
  and journeys.
- **Journey replay**, **Runtime exhibits** and **Evidence links**: the review map, the attestation and the
  command that checks it, the certificate command and [`why REQ-ID`](intent-blame.md).

Local paths show as `.`, `~`, `$TMPDIR` or `pytest-of-$USER`, and known secrets are redacted, so the packet can
be shared. Record commands with relative arguments, because any other absolute path stays as recorded.

## Plans kept outside the target

A plan folder may lie outside the target, such as in a folder of plans for several repositories. The packet is
then written there, and its first line names the repository, the target's place in it, the commit, and
`with uncommitted edits` when the target is not clean. If the commit that holds the change leaves the plan out,
build the packet again after it. Give the approver the file or a [bundle](#share-exhibits-with-a-reviewer).

Such a plan has no [attestation or certificate](attestations.md#build-and-verify-locally), which must reread it
below the target root, and `why REQ-ID` needs `--planning-dir`. A
[prepared team plan](collaboration.md#bind-a-nicodeen-plan) in a linked worktree goes when `git worktree remove`
deletes it, so share its packet first.

A plan's files stay in one root. `external-plan-file` refuses a brief, section or link outside it, a link to a
folder, and a plan folder that is or holds the target root.

## Findings that carry evidence

The [reviewer](../agents/reviewer.md) numbers each finding, cites `path:line` or `path:start-end`, and backs it
with a `- Quote:` of at least 8 characters, spaces not counted, copied from the file as it now reads, or a
`- Receipt:` naming a captured run in the plan's `implementation/verification/`, as a path from the target root
or an absolute one. For removed code, quote the nearest line that remains. Save each review verbatim in
`planning/feature/implementation/code_review/` as `NAME-review.md`, or `NAME-review.json` for a saved provider
result. Then check it:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" review-findings check --report planning/feature/implementation/code_review/whole-change-review.md --planning-dir planning/feature --target-dir .
```

It writes `whole-change-review.findings.json` beside the report. A finding is `supported` when its lines exist
in a text file of the checkout, outside the plan's own files, and every quote and receipt holds. Otherwise it is
`unsupported`, with the reasons `no-location`, `outside-target`, `plan-file`, `missing-file`, `not-text`,
`line-out-of-range`, `no-evidence`, `quote-too-short`, `quote-not-found` or `invalid-receipt`. Bullets that cite
a location, and numbered items after `Reviewed:` or `Limits:` closes the list, are not findings and count in
`unread_items`.

| Refusal | What to do |
|---|---|
| `unparsed-report` | No numbered findings, not just `No findings.`, or an open code fence: rule its findings disputed as unsupported, as for a provider review that did not succeed |
| `capture-running` | A cited receipt is still being written: check again when that command ends |
| `report-outside-records`, `missing-report`, `invalid-report` | The file is elsewhere, missing, a link, not UTF-8, over 4 MiB or a findings record: save the review where and as the error says and check it again |

Only findings in `fix_loop` are verified and fixed. A supported finding merely quotes text that exists, so
verify it first. Rule an unsupported one disputed as unsupported and never fix it, unless one fresh check
confirms it:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" review-findings confirm --report planning/feature/implementation/code_review/whole-change-review.md --planning-dir planning/feature --target-dir . --finding F2 --expect-failure 'internal spaces were collapsed' -- python3 tests/probe_labels.py
```

- Before you run the probe, pass the exact line the product failure should print, 8 to 500 characters
  (`invalid-diagnostic`). It counts only when the check ends with its own nonzero exit and prints that line,
  with each stream at most 2,000 bytes: longer output never confirms. Exit 0, 125, 126, 127 or 130, a timeout, a
  source edit and a setup error give `not-confirmed`. Read `output_tail` to check the cause.
- It runs once in the target, without a shell, under `--timeout` (540 seconds by default) and any
  [verification allowance](../skills/implement/references/verification.md#allowance).
- The latest run for a finding decides, in this checkout only. Checking an unchanged report again keeps its
  runs.
- Keep a probe script outside the repository, or the integration receipt goes stale.
- Other refusals: `missing-command`, `invalid-timeout`, `unknown-finding`, and `unchecked-report`,
  `invalid-record` or `changed-report`, which need the report checked again.

## Runtime exhibits

A [user test](../skills/user-testing/SKILL.md) may leave screenshots, transcripts, clips and saved responses. Keep
them outside the repository and record each one with the requirements it shows and the commit tested:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" usertest-exhibit --planning-dir planning/feature --target-dir . --evidence-dir ~/nicodeen-evidence/feature --file home.png --req REQ-001
```

Repeat `--req` for more, and add `--commit` when the test ran on a commit other than `HEAD`. The entry in
`implementation/code_review/exhibits.json` holds an ID (`E1`, `E2`), the file's name, kind, size and SHA-256,
and for `HEAD` whether sources were uncommitted. Recording a file again replaces its entry.

| Kind | Suffixes |
|---|---|
| Screenshot | `.png`, `.jpg`, `.jpeg`, `.gif`, `.webp` |
| Clip | `.mp4`, `.webm`, `.mov` |
| Transcript | `.txt`, `.md`, `.log` |
| Response | `.json`, `.html`, `.xml` |

Transcripts and responses are scanned for secrets: `exhibit-secret` names the lines, so replace each secret with
`[REDACTED]` and record the file again. Other refusals: `not-a-folder`, `evidence-inside-target`, `not-a-file`,
`invalid-name`, `unsupported-exhibit`, `exhibit-too-large` (over 64 MiB), `not-utf8`, `unknown-requirement` and
`unknown-commit`.

Exhibits verify nothing. Never record one as delivery acceptance or verification evidence.

## Share exhibits with a reviewer

A clone sees only the exhibits' names and digests. To give a reviewer copies, bundle them with the packet:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" review-packet --planning-dir planning/feature --target-dir . --bundle ~/review-bundles/feature
```

The bundle must be a new or empty folder outside the repository and the plan's (`invalid-bundle`). Each exhibit
is copied to `exhibits/` after its digest is checked (`exhibit-changed`), and missing or changed ones are listed
in `exhibits_not_here`. Screenshots and clips are never scanned: the result lists them as `unscanned`, so look
at each for tokens and personal data before you share the folder, whose files only you can read. Nothing is
uploaded.

## Product direction and journey replay

Put four single lines under one heading in the canonical plan: the section of a one-section plan, or
`codex-plan.md`.

```markdown
## Product direction
Decision: Keep the last successful list visible while refreshing
User impact: Shopkeepers can keep reading open orders on a slow connection
Exclusions: Offline editing
Retirements: The full-page loading screen
```

Use `none` for a deliberate absence; a missing line shows as `unknown`. Check them against the request before
you approve.

For each declared journey, the replay shows the actor, starting state, action, expected result, exit status and
any [driver observation](features.md#report-a-journey-observation). An observation explains a failure and proves
nothing. Before you run a journey yourself, read it in `sections/SECTION.md`: long, inline or sensitive commands
appear only there. Keep secrets out of declared journeys.
