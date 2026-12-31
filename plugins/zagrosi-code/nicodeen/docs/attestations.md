# Proof-carrying pull requests

A finished nicodeen run can ship an
[in-toto Statement v1](https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md) that says how the
change was built and binds that account to the exact source tree. A reviewer or CI job checks it offline, and
GitHub can sign it without keys.

## What a statement proves

The subject is the commit's Git tree without the statements under `.nicodeen/evidence/` or `.forge/evidence/`,
so committing one changes nothing it attests. The predicate,
`https://github.com/zagrosi-code/zagrosi-forge/attestations/evidence/v2`, records:

- the requirements and the sections that cover each one;
- each section's red runs, green run, waiver, review verdict, deviations, compatibility mode, re-anchors and
  journeys;
- the integration run, and the whole-change rulings with the reviewer's model;
- the SHA-256 of every planning file and receipt it came from.

A captured run carries its argv, exit code, times and digests. The schema is
[scripts/forge/schemas/forge-evidence-v2.schema.json](../scripts/forge/schemas/forge-evidence-v2.schema.json);
ignore fields you don't know. Statements built before the red-run gate use
`https://github.com/zagrosi-code/zagrosi-forge/attestations/evidence/v1`
([schema](../scripts/forge/schemas/forge-evidence-v1.schema.json)), which verify still reads.

It doesn't prove that the tests are good or the records true: an agent wrote them. A signature proves only which
workflow published the statement from which commit.

## Build and verify locally

Before the run, stop Git from converting the bytes that get hashed: commit `/.nicodeen/evidence/** -text` and,
for a committed planning folder, a line such as `/planning/** -text` in `.gitattributes`. An ignored `planning/`
also hides `.nicodeen/evidence/planning/`, so write `/planning/`. Changing either file later stales integration.

Build after Finish, in the checkout where the run happened, once the change is committed. The planning folder
must lie below the repository root; a plan kept elsewhere gets a
[review packet](review-packet.md#plans-kept-outside-the-target) instead.

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" attest-build --planning-dir planning/feature --target-dir .
```

It writes `.nicodeen/evidence/planning/feature.intoto.json`; commit it on its own. Building signs nothing and
uses no network.

| Refusal | Cause |
|---|---|
| `not-git`, `dirty-worktree`, `unreadable-worktree` | No repository, uncommitted changes, or a folder closed to you that may hide some |
| `unsupported-plan`, `external-plan-file` | Not a compact plan, or a plan file outside the target |
| `invalid-evidence-path` | A link or ignored path on the way, or a planning path with characters other than letters, digits, `.`, `_`, `-` and `/` |
| `unproven-sections`, `incomplete-sections` | Blocked, disputed or unrecorded sections, or another checkout's records |
| `failed-integration`, `stale-integration` | Capture integration again |
| `missing-finish-review` | No saved `Whole-change rulings:` note |
| `invalid-record`, `untracked-record`, `converted-record` | A record it can't read, only some records committed, or Git converts one |
| `invalid-predicate` | The evidence fails verify's own checks: `errors` lists them with the codes below |
| `invalid-schema` | This install's schema file changed: reinstall nicodeen |

Statements hold commands, notes and rulings, never captured output. A `private-path` warning points at each
string that names your checkout or home folder, so record commands with relative arguments from the first run.
Receipts in a committed planning folder hold this checkout's absolute path whatever you run.

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" attest-verify --statement .nicodeen/evidence/planning/feature.intoto.json
```

Verify only reads: it never runs a recorded command. `--pretty` prints a report. It refuses with `not-git`,
`unreadable-worktree` and `invalid-schema` as build does.

| Problem | Codes |
|---|---|
| The statement is malformed | `invalid-statement`, `schema`, `subject-mismatch`, `invalid-time`, `duplicate-requirement`, `duplicate-section` |
| Its story doesn't hold | `unbuilt-section`, `unknown-section`, `uncovered-requirement`, `unknown-requirement`, `failed-green`, `failed-integration`, `invalid-red`, `no-red-run`, `unchanged-since-red`, `invalid-waiver`, `red-after-green`, `late-red-out-of-order` |
| A `deferred` section isn't declared in the rulings, as in `{model}: Reviewed: section-01-api, section-02-ui.` | `uncovered-deferred-review` |
| It doesn't fit the checkout | `tree-mismatch`, `dirty-worktree`, `invalid-evidence-path` |
| The committed records differ | `missing-record`, `record-digest-mismatch` (on every record, usually converted line endings), `invalid-record`, `external-plan-file`, `recollect-mismatch`, `recollect-failed` |

- With the planning folder in the checkout, verify rehashes every record, says so in `records_checked`, and
  collects the predicate again. That needs the release that built the statement: another one warns
  `recollect-skipped`. Without the folder it warns `records-not-checked`. `--require-records` turns both into
  errors.
- `no-red-run` means no waiver and no captured failing run of the green's command on another source tree; see
  [red runs](../skills/implement/references/verification.md#red-runs). For sections from before that gate
  (`pre_gate`), a missing or same-tree red run only warns, labelled `(pre-gate)`.
- `--changed-since REV` verifies every statement changed since the merge base, and passes when there is none. It
  refuses `invalid-revision` without a merge base, as in a shallow clone, and `invalid-statement-path` for a
  name build wouldn't write.
- `--predicate-output FILE` writes one verified predicate for signing, or refuses with `predicate-output`.

After any later commit, a merge of the base included, capture integration again with `implement-verify` without
`--section`, commit the records, then build and commit the statement in the same checkout. The rulings carry
over. Commit the whole planning folder or none of it.

## Sign in GitHub Actions

Pull requests verify, and pushes to the default branch verify, then sign. Pin `NICODEEN_COMMIT_SHA` to the
nicodeen release your team builds with, and move the pin in the pull request that moves the team.

```yaml
# .github/workflows/nicodeen-evidence.yml
name: nicodeen evidence
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  verify:
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with: {path: repo, fetch-depth: 0, persist-credentials: false}
      - uses: actions/checkout@v7
        with: {repository: zagrosi-code/nicodeen, ref: NICODEEN_COMMIT_SHA, path: nicodeen, persist-credentials: false}
      - run: python3 nicodeen/scripts/zagrosi_skills.py attest-verify --target-dir repo --require-records --changed-since "origin/$BASE_REF" --predicate-output "$RUNNER_TEMP/predicate.json"
        env: {BASE_REF: "${{ github.base_ref }}"}
  sign:
    if: github.event_name == 'push'
    runs-on: ubuntu-latest
    permissions:
      contents: read
      id-token: write
      attestations: write
    steps:
      - uses: actions/checkout@v7
        with: {path: repo, fetch-depth: 0, persist-credentials: false}
      - uses: actions/checkout@v7
        with: {repository: zagrosi-code/nicodeen, ref: NICODEEN_COMMIT_SHA, path: nicodeen, persist-credentials: false}
      - id: verify
        env: {BEFORE: "${{ github.event.before }}"}
        run: |
          python3 nicodeen/scripts/zagrosi_skills.py attest-verify --target-dir repo --require-records --changed-since "$BEFORE" --predicate-output "$RUNNER_TEMP/predicate.json" > "$RUNNER_TEMP/report.json" || { cat "$RUNNER_TEMP/report.json"; exit 1; }
          echo "statement=$(jq -r '.statements[0].statement // empty' "$RUNNER_TEMP/report.json")" >> "$GITHUB_OUTPUT"
          echo "type=$(jq -r '.statements[0].predicate_type // empty' "$RUNNER_TEMP/report.json")" >> "$GITHUB_OUTPUT"
      - if: steps.verify.outputs.statement != ''
        uses: actions/attest@v4
        with:
          subject-path: ${{ steps.verify.outputs.statement }}
          predicate-type: ${{ steps.verify.outputs.type }}
          predicate-path: ${{ runner.temp }}/predicate.json
```

- `--require-records` makes CI collect every predicate again. Drop it only if planning folders aren't committed.
- `--predicate-output` allows one changed statement per pull request.
- Make the pull-request job a required check and require up-to-date branches: a branch merged behind its base,
  or batched by a merge queue, has a tree no statement binds. If the sign job fails, nothing is signed: rebuild
  on the new base in the original checkout and merge the statement in a new pull request.
- No secrets are needed. `id-token: write` gets a short-lived Sigstore certificate for the workflow, and
  `attestations: write` stores the attestation, whose subject is the statement file.

## Check a signed statement

At the commit that last changed the statement (`git log -1 --format=%H -- STATEMENT`). The check
reads the statement's own type with `jq`:

```bash
gh attestation verify .nicodeen/evidence/planning/feature.intoto.json --repo OWNER/REPO \
  --predicate-type "$(jq -r .predicateType .nicodeen/evidence/planning/feature.intoto.json)" \
  --signer-workflow OWNER/REPO/.github/workflows/nicodeen-evidence.yml --source-ref refs/heads/main
python3 "{plugin_root}/scripts/zagrosi_skills.py" attest-verify --statement .nicodeen/evidence/planning/feature.intoto.json
```

Always pin `--signer-workflow` and `--source-ref`: any workflow can sign any predicate, and a pull request runs
its own workflow file. Add `--deny-self-hosted-runners` if you sign only on GitHub-hosted ones.

## Delivery certificates

A certificate turns a verified statement into one HTML page for a client: what was delivered, how each
requirement was built and tested, the rulings, and what it doesn't prove. The page embeds the statement and the
commands that recheck it.

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" certificate build .nicodeen/evidence/planning/feature.intoto.json
python3 "{plugin_root}/scripts/zagrosi_skills.py" certificate verify ../repo-feature.certificate.html
```

Build runs the checks of `attest-verify --require-records` and writes `<checkout>-<plan>.certificate.html`
beside the checkout, or to `--output`, never inside the work tree. Send the file; don't commit it.

| Code | Cause |
|---|---|
| `not-git`, `unreadable-worktree`, `invalid-statement`, `invalid-evidence-path` | As for attestations |
| `unverified-statement` | The checks failed; `errors` lists them |
| `non-canonical-statement`, `uncommitted-statement` | The file isn't what `attest-build` wrote, or `HEAD` doesn't hold it |
| `certificate-too-large`, `invalid-output` | The page or its place is refused |
| `records-not-committed` (warning) | A client needs a copy of the planning folder to recheck it |
| `invalid-certificate` | Verify: missing, over 64 MiB, or without exactly one statement |
| `renderer-mismatch` | Verify: another release made it, so use that release |
| `certificate-mismatch` | Verify: any other edit; `first_difference` names the line |

The page loads nothing, runs no script and shows home paths as `~/…/NAME`, but the embedded statement keeps them
whole, so heed the `private-path` warnings.

A client checks it without trusting you: clone the repository, check out the commit that last changed the
statement, put the release that built it beside it, and run the commands the page prints. Without a signature,
it shows only that the evidence fits the repository.

## Limits

- Signing needs GitHub Enterprise Cloud for a private repository, and works on every plan for a public one,
  where signed statements are public.
- A pull request without a changed statement passes `--changed-since`: require one with a separate check.
- A new default branch or a force push can fail the sign job with `invalid-revision`.
- A sparse checkout counts as dirty.
- On Windows, run `git config core.longpaths true` before you add or check out planning records, on CI too, or
  their long names fail.
- Verify can't recheck `built_at` or that integration ran on the attested tree, so rebuild a statement rather
  than edit it.
