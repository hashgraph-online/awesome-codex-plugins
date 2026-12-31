# PR stacks and delivery evidence

`delivery` commands track dependent PRs and what reached each environment. They read local Git refs and keep
evidence in `forge-delivery.json` in the Git common directory, so linked worktrees share it and clones don't.
They never fetch, switch branches, change refs or open PRs, and only `delivery sync` contacts GitHub. Fetch
first. For a first stack, follow the [delivery guide](https://zagrosi-code-nicodeen.docs7.io/delivery).

The examples run from a nicodeen checkout. With an installed plugin, use its launcher's absolute path. Pass
`--target-dir` for a repository elsewhere.

## Track a stack

Register a parent before its children, with the full refs of the PR's head and target. `--expected-base` checks
the base against a full SHA.

```sh
python3 scripts/zagrosi_skills.py delivery track --pr 71 \
  --head-ref refs/remotes/origin/products --base-ref refs/remotes/origin/main
python3 scripts/zagrosi_skills.py delivery track --pr 72 --parent 71 \
  --head-ref refs/remotes/origin/warehouse --base-ref refs/remotes/origin/products
```

Record the commit CI tested, or pass `--checkout` for a clean worktree's HEAD:

```sh
python3 scripts/zagrosi_skills.py delivery test --pr 72 --tested-sha "$TESTED_SHA" \
  --source "$CHECK_URL" --actor ci
python3 scripts/zagrosi_skills.py delivery status --pr 72 --history
```

A pass counts for a head that contains its current base, or for a test merge whose two parents are that head and
base. `--outcome` records a failed or skipped test, and `--check NAME` tells several checks apart.
`verification.status` becomes `recheck` when the head, the base or a parent PR changes, and the `changed` fields
say which. Without `--pr`, `status` lists every tracked PR.

After a squash merge, record the landing SHA and original head as below, and a test of that SHA. Retarget the
child to its new base with `track --pr 72 --parent 71` and the new `--base-ref`, rebase it, rerun its check and
record the new SHA and its review. Earlier evidence stays.

## Hand over a checked group

Create the [section group](section-groups.md) with this PR's ID as `--pr`, and save the JSON of
`section-group verify`:

```sh
python3 scripts/zagrosi_skills.py delivery test --pr 72 \
  --group-report /tmp/warehouse-check.json --source "$CHECK_URL" --actor ci
```

`verification.checks` lists the sections, command, run, commit, tree and upstream revisions it covered.
Importing it again keeps its original time and freshness. For a report without times, add `--observed-at`.

## Record what happened

Record each outcome on its own. `--actor` names who produced the evidence and `--source` the job, review or
message; `--observed-at`, with a timezone, dates an earlier event.

```sh
python3 scripts/zagrosi_skills.py delivery observe --pr 71 --stage review --outcome approved \
  --sha "$PR_HEAD" --base-sha "$REVIEW_BASE" --actor reviewer --source "$REVIEW_URL"
python3 scripts/zagrosi_skills.py delivery observe --pr 71 --stage merge --outcome merged \
  --sha "$MERGED_SHA" --head-sha "$PR_HEAD" --actor maintainer --source "$PR_URL"
python3 scripts/zagrosi_skills.py delivery observe --pr 71 --stage ci --outcome passed \
  --sha "$MERGED_SHA" --ref refs/remotes/origin/main --actor ci --source "$WORKFLOW_URL"
python3 scripts/zagrosi_skills.py delivery observe --pr 71 --stage deploy --outcome skipped \
  --sha "$MERGED_SHA" --environment production --actor ci --source "$DEPLOY_JOB_URL"
python3 scripts/zagrosi_skills.py delivery status --pr 71 --environment production
```

| Stage | Outcomes | Required identity |
|---|---|---|
| `review` | `approved`, `changes_requested`, `dismissed`, `pending` | Reviewed head and its base (`--base-sha`) |
| `merge` | `merged`, `open`, `closed` | Observed SHA and original head (`--head-sha`) |
| `ci` | `passed`, `failed`, `skipped`, `pending` | Checked SHA and the head or target `--ref`; PR CI also takes `--base-sha`, and after a merge only CI on the landing SHA and target ref counts |
| `deploy`, `live` | `passed`, `failed`, `skipped`, `pending` | SHA and `--environment` |
| `acceptance` | `accepted`, `rejected`, `skipped`, `pending` | SHA and `--environment` |

- A merge needs a local target ref whose history holds the landing SHA. For a fast-forward whose target moved
  since you last tracked the PR, add the pre-merge `--base-sha`. Take the original head from the hosted PR.
- Evidence that no longer matches reads `stale` with its old outcome and source, and a stage without evidence
  `unknown`. Without `--environment`, so do deployment, live and acceptance; `environments` lists the names to
  pass. `--history` shows every record.
- nicodeen checks commits, ancestry and scope. You vouch for sources and actors.
- For a reviewer, `delivery status --pr 42 --environment uat --format markdown` writes a handoff without command
  output or local paths.

See [required checks and sign-offs](required-checks.md), [release artifacts](delivery-artifacts.md) and the
[runnable handoff](../examples/release-handoff/README.md).

## Refresh from GitHub

`delivery sync` reads a tracked PR's reviews, checks and commit statuses through a signed-in GitHub CLI, using
GET requests only. Track the PR under its GitHub number, with refs whose branch names match GitHub's. The first
sync ties the number to that GitHub.com repository.

```sh
python3 scripts/zagrosi_skills.py delivery sync --repo OWNER/REPO --pr 71
python3 scripts/zagrosi_skills.py delivery status --pr 71 --environment production --format markdown
```

A missing commit, moved head or incomplete answer stops the import and changes nothing. Success means the import
worked, not that the stages passed.

- **Review:** each reviewer's latest decision on the exact head; requested changes and dismissals outrank
  approvals. GitHub still decides who may merge.
- **CI:** Actions jobs by commit and branch. After a merge, only a push run on the landing commit counts. A
  missing job stays pending.
- **`unscoped`:** commit statuses and third-party checks without a verified branch. They can block a pass but
  never make one.
- Deployment, live checks and acceptance keep their own observations.

## Rehearse a merge

A rehearsal merges tracked PRs in order into a disposable checkout and runs your command there, with your
permissions, so use revisions you trust.

```sh
python3 scripts/zagrosi_skills.py delivery rehearse --base-ref refs/remotes/origin/main \
  --pr 71 --pr 72 -- python3 -m pytest tests/integration
python3 scripts/zagrosi_skills.py delivery rehearsal-status --base-ref refs/remotes/origin/main \
  --pr 71 --pr 72
```

A conflict stops it, and so does a check past `--timeout`, which goes before `--` and defaults to 540 seconds. A
run that changes the checkout can't pass. The latest receipt for that base and order turns stale when a head,
base or landing moves. Both commands exit nonzero unless the result is a current pass. A rehearsal is no
evidence of a PR check, merge or deployment.
