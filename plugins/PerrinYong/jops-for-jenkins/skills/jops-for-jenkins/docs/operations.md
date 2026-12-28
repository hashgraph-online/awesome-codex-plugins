# Operations

English | [简体中文](operations.zh-CN.md)

Use the active Skill’s selected `jops` from the caller’s directory. For Windows DPAPI use `tools/invoke-jops.ps1 -- <command>`. See [authentication](authentication.md). Place options before positional arguments.

## Frequent path

Substitute non-secret project inputs and nodes. Only run the second command for an authorized new build after checking for duplicates. Use the actual build number from that ticket in the third command.

```sh
jops run preflight --param BRANCH=main --node windows --node macos team/app
jops run trigger --apply --follow --progress stages --out new-ticket.json --param BRANCH=main team/app
jops run report --match '*manifest*.json' --dir archive-42 team/app 42
```

1. `lookup` gives visible queue status, running numbers, the latest match and available SCM revisions. The default window is 25 builds, `--limit` up to 100. `config` covers SCM, branch spec, script, concurrency, retention and parameters. Repeat `--param` to match history and include corresponding string defaults. Alternatively use `--show-default`. Boolean defaults and choices appear automatically. Sensitive names and password types omit values. Review `parameterMismatches`, `missingNodes` and `unverified`. Exit 0 confirms the query only. Recheck write permission, moving refs and concurrency separately.
2. Repeat `--node` for names or exact labels. With no selection preflight tries static assignedNode. Verify dynamic pipelines and complex labels separately. `--progress stages` emits changes, preferring Pipeline REST and trying incremental console markers when unavailable. `observed` proves stage entry only. `truncated` or `unavailable` signals incomplete evidence. Resume with the original ticket.
3. Reports contain result, duration, visible nodes, SCM, stages, archive links and unknowns. `--full` expands the build and archive listing. Check `summary.result`. Other checkouts can belong to other repositories. Project rules govern multi-node source, gitlinks and external delivery receipts.

### Inspect on demand

```sh
jops job inspect --show-default BRANCH team/app
jops job review config.xml
jops job diff before.xml after.xml
jops node inspect --all
jops node doctor --all
jops run watch --progress stages --file new-ticket.json
jops artifact fetch --match '*.json' --sha256 --dir json-42 team/app 42
```

- `job review` checks local Pipeline XML without connecting. It reports SHA-256, definition and explicit flags only. Omitted flags are unknown. `job diff` reports paths and hashes without raw values. For changes keep export, plan, confirmation, apply and readback. `node doctor` reads state, labels and executors only. Verify tools and workspace access separately. For identity and routes see [authentication](authentication.md).
- `run report` downloads only with `--match`. `artifact fetch` requires a pattern. Match the basename or a full slash-separated relative path. `*` does not cross directories. Files go into a new flat directory, temporary by default. Empty matches, duplicate names, unsafe paths, redirects and overwrites fail. `--max-bytes` caps total bytes, default 512 MiB. Each file always includes byte count and SHA-256. For large files adjust per-request `--timeout` (30s by default) and overall `--wait` (15m by default). Supply a trusted `--expected-sha` to verify a single match. A nonzero exit with `partial=true` lists completed files before a later failure. Reject the batch until fully verified.

## Start with what you know

For a known run, use `jops run inspect team/app 42` for archives or `jops run diagnose --max-bytes 8192 team/app 42` for failure evidence. Missing tests, stages, plugins or permissions cannot establish success.

### Parallel build failures

If the console ends with another branch's output, start with `sources.failedSteps.data[]` in `run diagnose`. For example, the console might only say “exit code 7” while the failing step shows the missing header.

```json
{"stageId":"6","stage":"Build","branch":"compiler","stepId":"11","step":"Windows Batch Script","log":{"status":"available","data":"MISSING_HEADER_123 \r\n"}}
```

JOps asks the [Pipeline REST API](https://github.com/jenkinsci/pipeline-stage-view-plugin/blob/master/rest-api/README.md) for up to four `FAILED` stages and four distinct failed steps per build. It follows unambiguous parent links to a branch label and reads each step's `wfapi/log`. Nested stages can hide the parent. An absent `branch` means unknown. Check all candidates before assigning a cause. An aborted sibling alone is insufficient evidence.

Check both `failedSteps.status` and each `log.status` for gaps or truncation. Step excerpts share at most half of `--max-bytes` (64 KiB total by default). The remaining budget goes to the merged console tail. If the plugin, permissions or step output are missing, use `sources.stages`, `sources.tests` and `sources.log` as available. To read earlier console output, use `jops run log --start 0 --max-bytes 8192 team/app 42` with the appropriate server byte offset.

### Missing Jenkins plugins

Start with the requested operation. `run diagnose` reads the build first. For example, if `sources.stages` contains the following fields, the controller did not list the REST plugin. Check `sources.log.status` and `sources.tests` for evidence you can still use.

```json
{"status":"unavailable","httpStatus":404,"plugin":{"id":"pipeline-rest-api","state":"absent"},"fallback":"sources.log"}
```

- `status` describes the endpoint. A 401/403 means `inaccessible`. A 404 alone cannot establish why the data is unavailable. For missing evidence JOps shares one short plugin inventory query across gaps. It does not require administrator access for ordinary diagnosis.
- `plugin.state` describes the dependency. `absent` means the ID was missing from a readable inventory. `disabled` or `inactive` calls for checking enablement, dependencies, load errors and pending restarts. For `inaccessible` or `unknown`, ask an administrator to check access and the installed list. With `active` and a missing endpoint, check routing, compatibility and whether the build published the requested data.
- `finding` describes the stages returned. `failedStages` means at least one `FAILED` stage. `noFailedStages` means none of the returned stages was marked `FAILED`. `noStages` means an empty list. Neither proves build success. Known non-Pipeline builds return `notApplicable`. For `run report` and `--progress stages`, check `progress.stageEvidence` on fallback.
- Check `sources.tests.plugin` for missing JUnit reports, `source.plugin` on JCasC access errors and `plugins[]` in Pipeline job plans. Apply rechecks recognized dependencies and blocks known missing, disabled or inactive plugins. An unreadable inventory leaves requirements unverified. `discover` also reports `workflow-multibranch` for information only.

#### Install only after approval

If the controller uses a managed image or plugin list, propose the change there. Otherwise preview one supported ID (`pipeline-rest-api`, `junit`, `configuration-as-code`, `workflow-job`, `workflow-cps`, `git` or `git-client`). The preview checks the controller and current state. It does not resolve versions or transitive changes. Review those in the approved Update Center. Use the administrator path if exact versions must be pinned.

```sh
jops plugin install --profile ci pipeline-rest-api
jops node tools --profile ci
```

Proceed only for `planned` and explicit approval of the controller, plugin and dependency changes. Use an authorized administrator profile with [pinned Java and controller CLI](node-registration.md). Jenkins selects the version from its Update Center and may install or update dependencies. JOps calls `install-plugin ID -deploy` once and never requests a restart.

```sh
jops plugin install --profile ci --apply pipeline-rest-api
```

For `verified` or `unchanged`, repeat `jops run diagnose --profile ci team/app 42` on the **original** build. Confirm that stages are readable and check individual step logs. For other workflows repeat the read or regenerate the plan. Do not repeat a write. `blocked` or `verification-required` needs investigation before retrying.

If access, trusted tools, Java TLS or deployment policy prevents installation, give the administrator the controller, plugin ID and missing evidence. Ask them to check **Manage Jenkins → Plugins → Installed plugins**, then **Available plugins → Pipeline: REST API** if absent. For other features search by the corresponding ID. Review dependencies and compatibility. Coordinate any required restart separately. Check `jops plugin inventory --profile ci` and the original operation after activation.

### Discover jobs and inputs

Use `jops job search --folder team android` for a case-insensitive substring of a visible child name. Omit the fragment to browse a named folder or omit the folder to search from root. Defaults are two levels and 20 results. Set `--depth` (1–5) and `--limit` (1–100). Search visits at most 20 folders and scans the first 500 entries in each. Omitted entries and 403/404 child folders set `truncated`. The latter count toward `skipped`. Jenkins can hide inaccessible items. Writes require the exact path.

`jops run params team/app` prefers configured names and types. Missing definitions or config 403/404 allow a history lookup. The latter set `configUnavailable`. Force `--source config` or `--source history --limit 25`. Historical counts never request values and cannot prove current allowed values.

Use each non-secret name once in `run find`, `run preflight` and `run trigger`. Keep literal commas with `--param X=a,b`. Use `--param-list 'P=["a","b"]'` only for plugins accepting repeated form fields. History compares arrays in order and treats ambiguous flattened lists as unknown. Preflight grants no permission. Trigger requires `--follow` for `--interval`, `--checkpoint` and `--progress`. Trigger rejects `--expected-sha`. Verify source separately.

Omit the number on `run inspect`, `run diagnose` or `run report` to read `lastBuild` and pin subsequent evidence to its number. It may still be running. Report download flags require `--match`. Watch and standalone downloads still require an explicit identity. See the [option index](commands.md).

### Find a build

Use `--result SUCCESS` or another terminal result and an inclusive `--since 7d`, `--since 24h` or RFC3339 timestamp. Summaries are per page. A full scan window returns `nextCursor` even if the next page is empty. Repeat filters with `--cursor VALUE`. Use absolute time for a fixed cutoff. Cursors bind the controller, job and prior boundary build. Restart if the boundary shifts. Pages are not a transactional snapshot.

```sh
jops run find --param BRANCH=main --param CHANNEL=candidate team/app
```

One read-only query scans the latest 25 builds by default. Set `--limit 1..100` to adjust. Without filters, the request excludes historical parameter values. Filters match each non-secret name and value exactly. Use `true` or `false` for booleans. Output excludes parameter values.

- `latest` identifies the highest matching build number, including failed or unfinished runs. If it has yet to succeed, `previousSuccess` shows an earlier matching success in the window when available. Summaries include up to five archive links. For `moreArtifacts`, use `run inspect` for the complete list.
- `buildable`, `inQueue`, `queueId` and `parameterNames` describe the job. `running` covers all active runs in the window. Online parameter names can lag behind the target Jenkinsfile. Unavailable status fields are null.
- `latest=null` means the visible window has no confirmed match. `unverified` counts missing parameters and values that cannot be compared. A lookup provides no concurrency lock. After an interruption or timeout, reconcile the ticket. Never retrigger from an empty result. Verify source SHA, checksums and external release status against the project contract.

### Run after authorization

```sh
jops run trigger --apply --follow --out ticket.json --checkpoint events.jsonl --wait 20m --param BRANCH=main team/app
```

Confirm the source, nodes, parameters and external write authorization. Use Credentials Binding inside the job for secrets. Reserve new files before triggering. Save the ticket to disk before tracking the same queueId. Omit `--follow` and `--checkpoint` to stop after saving the ticket.

`--follow` and `run watch --changes-only` report state changes with build details in `summary`. Only the first queue reason appears. Check the journal for countdowns and later changes. For every event and the complete `build`, use regular `run watch` or specify a new `--checkpoint` file, which syncs every event.

- JUnit can report `UNSTABLE` before a Pipeline ends. When Jenkins first marks a build complete with `UNSTABLE` and zero duration, the watcher rechecks that build once after 250 ms. A persistent `UNSTABLE` remains a non-success result. No build is retriggered.
- Resume with `jops run watch --changes-only --file ticket.json` or `jops run watch --changes-only --resume events.jsonl`. On queue 404, match only the queueId within the last 100 builds of the same job.
- Exit 3 means a final result other than SUCCESS. Exit 4 means the client timed out or stopped. Jenkins might still be running. The Windows launcher and binary preserve exit codes. `go run` maps nonzero exits to 1.
- On disconnect, invalid Location or ticket persistence failure, retain any known queueId and check the queue and history before doing anything else. Never trigger again automatically.

### Investigate further

Request only missing evidence. Use `jops node inspect worker-1` for an offline node and `jops queue list` for blocked work. Select Remote API fields directly when needed. This query retrieves the duration of the last completed build.

```sh
jops api 'job/team/job/app/lastCompletedBuild/api/json?tree=number,result,duration'
```

Save large responses to protected local files and read selectively. See [HTTP API](http-api.md) and [safety](safety.md) for deeper configuration through Jenkinsfile, JCasC, the official CLI and plugins.

## Job configuration

`job export --sensitive-output --out <private.xml> <job>` saves raw XML privately. Edit a copy minimally and preserve unknown plugin fields. You can also use Jenkins Job Builder `test` XML as input without implementing another job DSL.

`job plan --file desired.xml --out plan.json <job>` reads current configuration. Add `--create` for a new job under an existing folder. Plans report field paths, additions, deletions, changes and digests without sensitive values.

After review run `job apply --apply --file plan.json --snapshot <private-before.xml>`. Drift blocks changes. Use a single writer because a race remains between GET and POST. Jenkins defaults and other changes can produce verification-required. Review the differences and read back the actual configuration before accepting with `job verify --expected-sha <reviewed-actualSha> <job>`.

To recover, plan again using before.xml and apply the reviewed plan. Avoid blind snapshot uploads. Never automatically delete a newly created job as rollback.

[Maintenance](maintenance.md) owns installation, node onboarding and environment configuration. See [production practices](production-practices.md) for static multi-platform nodes, SCM and releases. This guide covers implemented `jops` job and build workflows.
