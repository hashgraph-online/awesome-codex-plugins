# Jenkins agent playbook

English | [简体中文](agent-playbook.zh-CN.md)

Identify where this task runs first. For new CI, local trials or mixed providers, see [project integration](project-integration.md). Use the tables for the Jenkins portion. Default to read-only. Confirm the target and effects before writes. Commands omit the `jops` prefix. Substitute project inputs.

Use the CLI selected by the active Skill. Keep `--profile NAME` on every live profile command. For a new connection run `doctor --profile NAME JOB`. For Windows DPAPI use `tools/invoke-jops.ps1 -- <command>`. Pass only non-secret parameters.

## “Why did packaging fail yesterday?”

1. **Identify the target.** Use a supplied link or number directly. Otherwise check project CI notes, pipelines and receipts for provider, job, branch and package. For local packaging, use the local log. Ask only for a discriminating clue, such as Windows client versus Android package.
2. **Use a calendar day.** Prefer the project time zone, stating a local fallback. Compute yesterday's and today's midnight separately. Select starts in that half-open interval and check runs ending across midnight. For the time of failure, verify the end or stage timestamp. The last 24 hours and latest failure can both select the wrong run.
3. **List candidates before fetching detail.** `run find` returns summaries. For individual rows, read a small metadata page as below. Timestamps and durations are in milliseconds. Narrow by time, branch and package. If needed, fetch the next page with an overlapping number, e.g. `{24,49}`. Report gaps caused by permissions, retention, missing times or shifting pages. Empty results cannot rule out a run.

   ```sh
   jops api --profile NAME 'job/team/job/app/api/json?tree=allBuilds[number,timestamp,duration,building,result]{0,25}'
   ```

4. **Diagnose.** The list only provides timing and status. For shortlisted runs use `run inspect team/app 42` for available SCM and artifact clues, checking project manifests as needed. Distinguish failures by number, time and target. Pin the number and use `run diagnose --max-bytes 8192 team/app 42`. Identify the earliest supported failure. Separate failed tests, process exits and lost workers from skipped downstream steps. Compare actual revisions, dependencies, tools and inputs with a passing run on the same branch and platform with similar parameters. Retrieve focused excerpts if truncated.
5. **Respond.** Give the run link, failing step, sanitized evidence, confidence, smallest repair and verification method. Separate the confirmed failure from hypotheses. Stop at diagnosis when asked why. If repair is authorized, reconcile partial uploads, signing and publication before separately confirming a rerun.

Example reply (illustrative): “Yesterday's Windows build #42 failed to archive `dist/app.zip`. The packaging log names `out/app.zip`, while the previous passing build wrote to `dist/`. Check whether the move was intentional and align the script and archive rule. Package contents remain unverified. No rerun.”

## Find a build

| Known | Run | Check |
|---|---|---|
| Folder only | `job search --folder team --depth 1` | Narrow the scope and check `truncated` |
| Recent success | `run find --since 7d --result SUCCESS team/app` | On a miss, continue with the same filters and `--cursor` if `nextCursor` is present |
| Latest execution | `run report team/app` | Pin the returned number for further checks, concurrent builds can start |
| Job, branch, version | `run find --param BRANCH=main --param VERSION=1.2 team/app` | `latest` is the newest match. Use `previousSuccess` only for history |
| Build number | `run report team/app 42` | Result, SCM, stage evidence and archive links |
| Failed run | `run diagnose --max-bytes 8192 team/app 42` | Start with [failed steps](operations.md#parallel-build-failures) and their logs. Cross-check JUnit and the console tail. Check external receipts separately |
| Queue delay | `queue list` → `node doctor worker-1` | Reason, labels, offline status, executors |
| Interrupted client | `run watch --changes-only --file ticket.json` | Follow the original queueId. Never retrigger blindly |

## Build and deliver

1. Read the target Jenkinsfile. Establish compile, package or release intent. List repository writes, uploads and tags.
2. Check the Jenkinsfile branch, target SHA and submodule pins. Lock all nodes to one SHA.
3. `run preflight --node worker --param BRANCH=main --param VERSION=1.2 team/app` → Check job-wide `inQueue` and visible `running` builds. Verify scope, parameters and SHA before reuse. Empty results cannot rule out a previous trigger.
4. For an authorized new build use `run trigger --apply --follow --progress stages --out new-ticket.json --param BRANCH=main --param VERSION=1.2 team/app`. Supply explicit scope and release flags.
5. `run report --match '*manifest*.json' team/app 42` → Verify each checkout. Read back manifests, packages and symbols per project contract. Match batch, size, SHA-256, URL, repository revision, upload receipts and tags.

**Report**　Build URL · result · actual SHA · version/batch · artifact URL/size/hash · external writes · unverified items

## Configure and maintain

| Situation | Shortest path |
|---|---|
| Private network timeout or 502 | Check proxy with `connection inspect` → `connection test`. Use `--no-proxy` where permitted. Reconcile timed-out POSTs first |
| Login failure | `auth check team/app`. Prefer a protected API token. Check identity for 401 and permissions or crumb messages for 403. No token per agent |
| Missing parameter | Check `parameters` via `job inspect team/app`, then the SCM branch and parameter registration. Never release just to refresh parameters |
| Create or edit a job | Create with `job render-scm` or privately copy XML via `job export`. Run `job plan` → authorize → `job apply` → review readback. Snapshot before updates |
| Online node lacks a tool | Check service identity, PATH, versions and permissions on the executor. Test Git and SVN from each node |
| Missing worker or CLI handshake failure | [Node registration](node-registration.md). Distinguish controller configuration, host provisioning and agent connection |
| Configuration ownership | Tools on nodes, paths in pipelines, inputs in parameters, secrets in Credentials bound only when used |
| Restructure a pipeline | Split checkout, environment, platform builds, assembly, verification and delivery. Preserve dependencies and artifact identity |
| Slow multi-node build | Parallelize independent work. Serialize shared copies. Keep Git objects on rebuild, clear only dedicated stale outputs, verify hashes and time cold/warm checkouts |
| Success without packages | Check inputs → skipped packaging → archive rules → external manifest. Compilation alone proves no delivery |
| Partial release | Check commits, uploads and tags separately. Resume missing steps only. Stop on identity or hash mismatch |
| Release an accepted batch | Where supported, pin the original batch and repository revision. Verify original bytes. Never silently rebuild, overwrite or retag |

[Commands and recovery](operations.md) · [Authentication](authentication.md) · [Nodes and platforms](production-practices.md) · [Maintenance](maintenance.md) · [API](http-api.md)
