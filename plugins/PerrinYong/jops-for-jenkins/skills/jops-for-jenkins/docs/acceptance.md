# Acceptance records

English | [简体中文](acceptance.zh-CN.md)

## 2026-12-28 · Diagnose before and after plugin installation

On Windows x64, the core-only and plugin-enabled Jenkins 2.568.3 fixtures passed. The final pair produced 669 schema-validated records, including the Windows PowerShell 5.1 package run. CLI, Skill and plugin installations verified the same fixture artifact. Core-only checks covered Freestyle (`notApplicable`), missing JUnit and missing JCasC.

`tests/e2e/test-real-jenkins.ps1 -WithPlugins -ExercisePluginInstall` started with 61 of 62 pinned plugins. On failed Pipeline #1, `run diagnose` reported `unavailable` and `pipeline-rest-api` `absent`, retained the console and omitted failed steps. `run report` fell back to the console. A local Update Center offered only the checksum-verified 2.41 archive. The official CLI installed it without restarting. Receipts were `planned`, `verified`, then `unchanged`. Reading the same #1 returned `failedStages` and step evidence. A passing Pipeline returned `noFailedStages`. Parallel log isolation still passed.

HTTP fixtures cover forbidden endpoints and inventory, disabled and inactive plugins, malformed responses and blocked writes. The isolated installation used existing dependencies. Public Update Center resolution, live permission changes, restarts and arbitrary Jenkinsfile dependencies were outside this run.

## 2026-12-27 · Isolated logs for parallel failures

On Windows x64, both disposable Jenkins 2.568.3 suites passed. The final run produced 605 schema-validated records. With 62 pinned plugins including Pipeline REST API 2.41, a worker ran a failing batch step in the `compiler` branch. A sibling then wrote more than 8 KiB. With `run diagnose --max-bytes 8192`, only the step log contained `MISSING_HEADER_123`. The console retained 8,171 bytes. A separate `error` step had no log, so the console kept its full budget. The core-only suite verified console fallback on a failed Freestyle job.

A separate nested-stage run exposed the stage and step but no branch link. JOps omitted the branch. Multiple failures, permission errors and a slow stage endpoint were tested with simulated HTTP responses.

## 2026-12-24 · Execution hosts

The [six native jobs for d4bf8af](https://github.com/PerrinYong/jops-for-jenkins/actions/runs/51392067747) passed on Windows, macOS and Linux, each on x64 and ARM64. Each host ran the new packages through its launcher, checked installation and upgrade, and validated five synthetic HTTP task records. The CLI, Skill and plugin ZIPs reported the expected architecture. As a separate check, the binary pinned by the marketplace (`bf4e6a4`) passed `doctor --offline` on every host. That published tree predates the shell launcher.

These tests cover the machine running JOps. Linux and macOS Jenkins workers still need separate validation.

The [previous CI run](https://github.com/PerrinYong/jops-for-jenkins/actions/runs/51377589865) ran the pinned 0.2.0-rc.6 binary on Windows x64, macOS ARM64 and Linux x64. It predates the shell launcher.

Local changes passed Go tests and vet on Windows x64 and Linux x64 (WSL2), checks of all 18 archives, isolated Codex installation and upgrade on Windows, and Linux source, CLI, Skill, plugin ZIP and GitHub tree checks. Linux exercised an empty PATH, profile routing, mismatched versions and platforms, missing binaries, and rendering a Windows node path from another directory. Both hosts passed the synthetic HTTP tasks (10 schema records combined). This run did not execute the new launcher on macOS or test a real Jenkins worker.

## 2026-12-23 · Inbound worker registration

On Windows x64, `tests/e2e/test-real-jenkins.ps1` with the disposable loopback Jenkins 2.568.3 fixture (without optional plugins) verified `node render`, official CLI WebSocket creation, HTTP readback and zero structural differences via `job diff` despite an XML 1.1 declaration. The test did not start the new worker or exercise a production proxy. The Windows CLI, Skill, Plugin, upgrade and desktop directory checks passed locally; no release was published.

## 2026-12-18 · Agent Skill discovery on Windows x64

Public tool tree `fae4cf37` (0.2.0-rc.6), isolated projects and temporary settings. Claude Code 2.1.352 passed strict catalog validation, installed the pinned GitHub plugin via a local catalog, listed the namespaced command at initialization and reported up to date after refresh. The `skills` CLI 1.11.0 also installed the project Skill directly from GitHub. Claude Code listed the standalone command. OpenCode 1.17.9, GitHub Copilot CLI 1.0.128 and Pi 1.10.0 resolved the shared project Skill. The native Windows binaries from the plugin and shared Skill matched and passed offline checks, XML rendering and review.

With both project directories present, OpenCode selected the Claude copy. Use one copy per session. The checks cover discovery and executable behavior. They do not measure model selection or live Jenkins access.

To repeat standalone discovery with installed CLIs run `python tests/distribution.py dist/VERSION --harness claude opencode copilot pi` against a native build. List only installed hosts. Add `--codex` for the separate Codex installation test. See [installation](distribution.md#other-agents).


## 2026-12-17 · Phase 1 offline baseline

Windows x64, Go 1.26.4. The same synthetic loopback HTTP fixture in `tests/agent_tasks.py` measured the CLI built from `79d2b78` with `--baseline` and the working tree without it. Tasks run independently. Output size can vary slightly with port length.

| Task | CLI calls (before → after) | HTTP requests (before → after) | stdout bytes (before → after) |
|---|---|---|---|
| T01 Find one name among 30 | 1 → 1 | 1 → 1 | 1051 → 202 |
| T03 Check the only successful build by branch | 1 → 1 | 1 → 1 | 307 → 307 |
| T16 Latest report | 2 → 1 | 4 → 3 | 708 → 401 |

The baseline used API listing and local filtering, `run find`, and find followed by report. Current paths use `job search`, `run find` and direct report. Five records passed the workflow schema, including parameter discovery and cursor output. Go fixtures cover shifted pages, inaccessible folders, duplicate inputs, list encoding, latest-build pinning and rejection before requests. No live model or production Jenkins was involved. Bytes do not measure model tokens. New real Jenkins tests were compiled only.

Substitute a native executable for BINARY and a fresh output path. Omit `--check` to regenerate the index. The check validates inline command and flag names in both Skill languages without executing examples.

```sh
python tools/command_reference.py BINARY --check
python tests/agent_tasks.py BINARY --records tasks.jsonl
python tests/validate_contracts.py tasks.jsonl
```

## 2026-12-17 · GitHub plugin with bundled tools

On Windows x64, Codex installed the staged `0.2.0-rc.5` plugin in an isolated home. All six binaries matched their platform ZIPs. With PATH empty, the installed Windows binary checked the connection, triggered and followed a build on loopback Jenkins 2.568.3, and verified its artifact. The packaged DPAPI launcher also authenticated. The 62-plugin suite passed and 430 records passed schema validation. This run executed only the Windows x64 binary.

## 2026-12-17 · Pre-release regression

On Windows x64, `0.2.0-rc.3` passed the isolated 62-plugin suite and 414 records passed schema validation. The [GitHub run](https://github.com/PerrinYong/jops-for-jenkins/actions/runs/49900431459) passed three native packaging checks and the core-only suite. The plugin suite failed on the expected FAILURE assertion. The original diagnostic omitted the actual result. Local records show an intermediate UNSTABLE followed by FAILURE. The exact remote cause remains unconfirmed. The regression test covers a transitional result and a genuine zero-duration UNSTABLE.

## 2026-12-17 · Desktop directory and independent CLI

Version `0.2.0-rc.2` replaces the offline-only prototype. Windows x64, Go 1.26.4. In temporary Codex homes, CLI 0.146.0 and 0.178.0-alpha.5 installed the extracted desktop plugin through a local catalog, discovered its single Skill and passed the bundled plugin upgrade test. The older CLI labels the local cache `local`. Verify the installed manifest and executable version. Checked local XML generation, review, diff, missing profiles, version mismatch and refusal to trigger without `--apply`.

On isolated Jenkins 2.568.3 with 62 pinned plugins, the separate CLI used a disposable profile for preflight and triggered one successful fixture build. Three installations checked the archived bytes. Windows DPAPI rejected alternate connection arguments and authenticated the fixture. The wider suite verified Job drift and recovery, a separate worker, JCasC, failure analysis, repair, downstream execution, stages, JUnit and artifacts. Validated 419 JSON records including distribution checks.

Tests exercised CLI commands directly. No live model session, production access, non-Windows runtime test or public directory review. See [distribution](distribution.md).

## 2026-12-16 · Local distribution candidate

Windows amd64 with Codex CLI 0.178.0-alpha.5 and Jenkins 2.568.3. The standalone skill and locally installed plugin were each discovered via Codex skills/list. Temporary homes kept the existing Codex installation unchanged. All three installations shared a profile and identical CLI bytes. A synthetic upgrade retained the profile. A mismatched version failed before connecting.

The installed plugin executable triggered one loopback fixture build. The CLI, standalone skill and plugin each fetched the archived evidence and checked its bytes. The separate worker required explicit label selection. The 62-plugin suite covered JCasC, downstream orchestration, failure diagnosis and configuration recovery. No production credentials or public distribution. Six OS/CPU targets were packaged. Native runtime coverage here is limited to Windows x64.

## 2026-12-16 · API token and build delivery

- Disposable Windows Jenkins 2.568.3 with 62 pinned plugins and a separate node. A valid DPAPI token and an unavailable password path authenticated successfully. Triggering, tracking, failure diagnosis, configuration repair, downstream orchestration, Pipeline REST stages, archive retrieval and JCasC checks passed. One controlled failure yielded 62 checkpoint events (17,405 bytes) and 5 stdout events (1,722 bytes). Poll timing affects counts. The core-only fixture also passed. Schema checks validated 400 records with plugins and 116 without.
- Read-only replay of a private historical build found 13 parameters, two nodes and two checkouts of the same SHA. Without the stage API, 33 stage entries were observed. Individual stage results remained unknown. All 11 replay records passed schema validation. Both report and standalone fetch returned the same 12,238-byte manifest. No live trigger, publication or configuration change.
- An isolated copy exercised cold compilation, cache reuse and invalidation after source and Go flag changes. Windows PowerShell and PowerShell 7 shared the cache.

## 2026-12-15 · Parameter lookup and compact tracking

A disposable Windows controller ran Jenkins 2.568.3 with 62 pinned plugins and a separate executor node. All jobs and identities were temporary. `tests/e2e/test-real-jenkins.ps1 -WithPlugins` passed. `tests/validate_contracts.py` validated 386 records across two JSONL files. Poll timing affects event counts.

- A success and a failure used identical inputs. `run find` distinguished the latest failure from the earlier success. We downloaded and verified the earlier archive. Tests also covered Pipeline queries, JCasC, node execution, repair and downstream orchestration.
- For the same controlled failure, `run trigger --follow` exited with 3. At 150 ms polling intervals the full checkpoint contained 63 events and 17,839 bytes. Stdout contained 5 events and 1,685 bytes, about 90.6% fewer bytes. This measures JSONL size for one run. Model token savings vary.
- Simulated endpoints covered parameter privacy, missing matches versus unavailable history, link encoding, queue countdown suppression, file reservation and resume without retriggering. A local HTTP fixture and temporary DPAPI identity verified launcher exit codes 2, 3 and 4 on Windows PowerShell and PowerShell 7.
- Go unit tests, vet and build passed. No production controller, external project distribution, Linux or macOS node was tested.

## 2026-09-05 · Initial acceptance

This record distinguishes real Jenkins runs, protocol simulations, cross-compilation and untested scenarios. The candidate had yet to establish broad production readiness.

## Real controller

Windows x64, Temurin JRE 21.0.12.1, Jenkins LTS 2.568.3, `/jenkins/` context, random loopback port and a separate JENKINS_HOME per run. Random test identities and API tokens stayed in ignored fixture directories. No user controller or real credentials were used.

Core Freestyle passed creation, updates, stale plan rejection, snapshot recovery, trigger, queue-to-build mapping, SUCCESS, FAILURE, bounded logs and absent optional plugin checks. The authenticated run took 16.53 seconds and produced 61 schema-valid records.

Real execution exposed two gaps in simulated coverage. Both were fixed.

- Jenkins XStream emits XML 1.1 declarations. The parser accepts the XML 1.0 character subset.
- `createItem` supplies defaults. Creation returned `verification-required` and two differences. Updating from a server export then returned `verified`. The initial normalization remained visible.

Local evidence lives in `.local/e2e-9030f02a0aad495e98a67a39b5988465/contracts.jsonl`. Never publish or commit the whole directory. It includes raw settings and test identities.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests/e2e/test-real-jenkins.ps1
# Optional plugin suite. Download and verify official plugins and dependencies.
powershell -NoProfile -ExecutionPolicy Bypass -File tests/e2e/test-real-jenkins.ps1 -WithPlugins
# Development validation dependency only.
python -m pip install jsonschema==4.26.0
python tests/validate_contracts.py <evidence-directory>/contracts.jsonl
```

## On-demand maintenance with real plugins

The run in `.local/e2e-c3fa8865c3704fb7981b8165b117e8cf` took 78.140 seconds for Go E2E excluding download and startup, including 60.17 seconds for maintenance. The workflow schema validated 375 records across two JSONL files.

- Official Plugin Installation Manager 2.15.0 resolved dependencies. `tests/e2e/plugins.lock.json` pins versions, GAV and SHA256 for 62 plugins, including Git, Git Client and the dependencies needed by the SCM renderer.
- Downloads use the official Jenkins artifact repository with an archive option, protected proxies, verified caching and resume. Installation requires matching whole-file SHA256. Archive throttling previously caused timeouts and no longer blocked this run.
- `examples/controller-node.yaml` set controller executors to zero. JCasC created a separate inbound Windows node connected via WebSocket. Its secret came from a file and stayed out of process arguments.
- `examples/maintenance.Jenkinsfile` checked global `CI_SITE`, node `JAVA_HOME` and `TOOLCHAIN_CHANNEL`, and job `withEnv` on the node. It ran Java and produced JUnit and an artifact.
- Jenkins created inline and Pipeline-from-SCM jobs and retained GitSCM, Jenkinsfile path and recursive submodules. The inline run succeeded. A controlled source change produced FAILURE. After collecting test, log and stage evidence, a plan/apply repair restored SUCCESS. The SCM job used an unreachable reserved domain to test configuration only, without external checkout.
- `orchestrate.Jenkinsfile` scheduled two checks and packaging with one worker executor. The upstream job held no executor while waiting. Both logical windows/macos branches invoked the Windows fixture. **macOS remained untested.**
- The CLI verified discovery, node lookup, plugin inventory and JCasC schema/check. Valid YAML succeeded. Invalid YAML returned exit 1 and JSON diagnostics. The check left systemMessage unchanged.

JCasC remains experimental. Only the listed versions and configuration were tested. No general semantic diff or transaction engine exists. The launcher stopped controller and node processes. Never publish the ignored `.local` directory containing caches, raw settings and synthetic identities.

## Protocol and CLI regression

`go test ./...`, `go vet ./...` and `go build -o .local/build/jops ./tools/jops` passed. Changed Go files were formatted with `gofmt`. Coverage included the following.

- Queue 404 recovery by queueId avoided selecting a different newer build.
- A 395 MiB **virtual** log tested tail failures, bounded reads and truncation cursors. No real Jenkins load test of this size was performed.
- Non-2xx responses, HTML logins, redirects, encoded path escapes, sensitive headers and JSON redaction.
- POST did not replay on ordinary 403, 500 or 503. Explicit crumb rejection allowed one handshake retry.
- Output reservation failure blocked the request. Checkpoints recovered torn lines. Failed builds returned 3. Client timeout left the server build running.
- config.xml drift, raw snapshots, post-write differences and unsupported XML inputs.

Earlier capability registry and workflow schemas passed Draft 2020-12 validation. Root `SKILL.md` and command help now describe capabilities. Workflow schemas still validate output. Tests covered offline Jenkinsfile rendering, source fidelity, sandboxing, overwrite refusal, int64 identity and persisting recovered correlations before build request failure. CI defines Go checks on three platforms, Linux race checks and Windows Core/plugin suites. Neither remote CI nor the race detector ran locally.

An independent agent used the structurally validated historical skill package for a read-only scenario involving a Windows node, JDK configuration, job creation and orchestration, and failure diagnosis. This clarified node/TCP preservation, shared revisions and rejection of UNSTABLE. No user efficiency study was performed. The sole entry point is now root `SKILL.md`.

## Architecture and remaining acceptance criteria

See [distribution](distribution.md) for the current matrix. Cross-compilation alone provides no runtime evidence.

Untested areas included real Multibranch, Linux/macOS nodes, enterprise SSO with proxies, production concurrent writes, controller restarts and real user diagnosis times. SHA checks provide no atomic server lock. Snapshot recovery lacks transactional rollback. Plugin secrets may evade redaction.

At this stage, release still required licensing decisions, target environment pilots, and measurements of time, recovery rate and missing evidence. Community drafts remained unpublished. Market validation was outstanding.

## Field experience · 2026-09-08

The following additions came from an anonymized multi-platform Jenkins migration and release.

- `connection inspect` detects private controller proxy interception offline. All HTTP workflows support per-call `--no-proxy`.
- `job render-scm` generates Pipeline-from-SCM GitSCM XML covering Jenkins credential ID, branch, Jenkinsfile path, recursive submodules and parent credential reuse.
- Guidance covers static Windows/macOS nodes, remote roots, executor isolation, agent Java, service identity, GitSCM, artifact ownership, partial publication and cross-runtime URI signing.

The registry then listed 22 capabilities. Local Go unit and CLI tests covered offline proxy inspection, direct transport, SCM XML, field constraints, sensitive URL rejection and exclusive output files. SCM configuration passed isolated Jenkins acceptance with `-WithPlugins`. The production case motivated the changes. The new `jops` commands did not touch production endpoints, credentials or configuration. Project identities, repositories, node paths and build implementations were excluded.

## Single capability system · 2026-09-08

The repository consolidated around root `SKILL.md`, `docs/`, `tools/`, `examples/` and `tests/`. It dropped separate skill distributions, capability registry, packaging scripts and the top-level `cmd/internal` product layout. Run the `jops` source under `tools/jops/` with `go run ./tools/jops`.

Post-refactor verification covered the following.

- `gofmt -w ./tools/jops`, `go test ./...`, `go vet ./...` and `go build -o .local/build/jops ./tools/jops` passed.
- `go run ./tools/jops help` and offline `connection inspect` passed.
- Core acceptance took 21.966 seconds for configuration, drift, recovery, queue/build, SUCCESS, FAILURE and diagnosis.
- The 62-plugin suite took 80.671 seconds for JCasC, a separate Windows agent, inline/SCM pipelines, repair, JUnit/artifacts/stages and single-executor orchestration.
- Three JSONL files across both runs contained 516 records valid under the Draft 2020-12 workflow schema.
- Relative Markdown links, PowerShell fixture syntax and Git diff whitespace checks passed.

This refactor changed layout and paths only. Real private SCM checkout, Linux/macOS agents, enterprise SSO and production workloads remained unverified.
