# Jenkins production practices

English | [简体中文](production-practices.zh-CN.md)

These practices come from a multi-platform CI migration and release. They apply across organizations, repositories and networks. The goal is reproducible, auditable and recoverable builds on static Windows/macOS nodes with private SCM, submodules, native tools and external release effects.

## 1. Choose the smallest suitable interface

Use this order of preference.

1. Repository Jenkinsfile, build scripts and declarative configuration.
2. Jenkins Remote API, job `config.xml`, JCasC and official CLI.
3. Before connecting a node, use SSH, WinRM or existing host management to install Java, the toolchain and the agent service.
4. Reserve Script Console or Remoting for specific bootstrap or recovery work that stable interfaces cannot handle. Require human approval, time limits and an audit trail.

Script Console can execute code on the controller and agents. JOps supplies no arbitrary Groovy or node command runner. Keep production configuration in Jenkinsfile, JCasC, job XML or host configuration sources so that it survives a session change.

## 2. Connectivity, authentication and proxies

### 2.1 Authentication

- [Jenkins authentication](authentication.md) defines login defaults, credential types and secret handling. Reuse protected shared credentials, authenticate per operation and prefer an API token.
- Modern Jenkins usually exempts token requests from crumbs. Fetch a crumb, retain the cookie and retry once only after an explicit missing crumb response.
- Treat HTML logins, external IdP redirects and `3xx` responses as authentication or proxy signals.

### 2.2 Private controller routed through a proxy

In one incident, host `HTTP_PROXY/HTTPS_PROXY` settings caused timeouts or `502` for a healthy private controller. Check routing offline first.

```sh
jops connection inspect --url http://jenkins.internal.example:8080
```

If a proxy is selected, prefer an exact `NO_PROXY` entry for the Jenkins host or IP. For a permitted one-off direct check, use this command.

```sh
jops discover --url http://jenkins.internal.example:8080 --no-proxy
```

`--no-proxy` disables proxying for this `jops` call only. Respect network policy and keep global proxy configuration intact. Output strips proxy URL userinfo.

## 3. Plugin installation is asynchronous

Inspect Core and installed plugins. Install only what the Jenkinsfile needs. Prefer Jenkins Plugin Installation Manager for dependencies and pin reproducible versions.

After initiating installation through Update Center, verify each step.

- Jenkins accepted the request.
- All dependencies downloaded and installed.
- Plugins are enabled and active.
- Any safe restart requirement is known.
- Job types and steps actually work after restart.

Failed mirror redirects, pending dependencies and required restarts can leave features unavailable after HTTP success. Check queued and active work and obtain authorization before a restart that may interrupt builds. Keep production inventories and fixture locks independent.

## 4. Static build nodes

### 4.1 Permanent agents

A self-managed physical host or long-lived VM usually uses a permanent agent. Jenkins persists its configuration. External operations teams maintain machines and tools. Reserve `Remote root directory` for agent workspaces. Use the Jenkins workspace or Pipeline `ws` for project paths.

Use distinct labels such as `windows-native`, `macos-signing` and `ohos-native`. Prefer restricting jobs to matching labels. Controllers typically have zero executors.

### 4.2 Safe parallel execution

Executors provide concurrency slots. Sharing fixed source paths, output directories, signing keychains, devices, ports or working copies creates races and cross-build contamination.

Start with one executor per static release node. Increase only after these checks.

- Each build has its own workspace and output directory.
- Tools support concurrency.
- Locks protect signing, devices and publication targets.
- Concurrent cache writes are safe.
- Concurrent builds on this node have passed validation.

Parallelize across nodes first when local paths are fixed.

### 4.3 Java and service identity

Match the agent Java version to the controller and Remoting baseline. When the shell defaults to an older JDK, set the agent launcher’s Java path explicitly. Leave host-wide defaults alone.

SSH logins and agent services can differ in PATH, SDKs and shell profiles. Use auditable sources for toolchain settings.

- Non-secret node properties.
- Explicit Pipeline `withEnv`.
- A repository or managed initialization script that the build explicitly loads with `source`.
- Jenkins Credentials Binding for secrets.

Print only necessary versions and non-secret paths. Avoid full `set` or `printenv` dumps.

## 5. Migrate local Git commands to GitSCM

Let Jenkins GitSCM manage checkout and store credentials in Jenkins Credentials. This standardizes checkout logs, bindings, revision tracking and submodule handling while reducing dependence on per-user Git settings.

Create a Pipeline-from-SCM job with the following workflow.

```sh
jops job render-scm \
  --scm-url ssh://git@git.example.com/team/repository.git \
  --credentials-id team-git-ssh \
  --branch '*/main' \
  --script-path ci/Jenkinsfile \
  --recursive-submodules \
  --parent-credentials \
  --out desired.xml

jops job plan --create --file desired.xml --out plan.json team/build
# Review and authorize the external write before applying.
jops job apply --apply --file plan.json
```

`render-scm` generates constrained, deterministic GitSCM job XML offline. It neither installs plugins nor tests credentials. For existing jobs, edit the source or a private export minimally. Preserve triggers, properties and unknown fields.

Private submodules often require `recursiveSubmodules=true` and `parentCredentials=true` when the parent credential has appropriate access. Record the final commit SHA in addition to the moving branch name.

For Windows path limits, shorten the remote root, job name and workspace first. Enable Git long paths according to policy if necessary. Avoid fixed shared checkouts as a shortcut.

## 6. Multi-platform pipelines

Prefer one top-level pipeline coordinating multiple nodes for a release. Centralize version, time and release state. Keep orchestration responsibilities in the top-level Jenkinsfile.

- Pin a single batch and immutable revision.
- Dispatch platform work to matching labels.
- Define timeouts, failure propagation and concurrency.
- Collect tests, artifacts and publication evidence.
- Enter stages with external effects only after explicit parameter selection or approval.

Keep compilation, signing, packaging and upload logic in project scripts. Local builds and Jenkins should share the same entry points.

Recommended defaults include serial execution per release job, an overall timeout, bounded build retention and `PUBLISH=false`. Where a switch distinguishes prebuilds from releases, share compilation and packaging entry points and isolate publication effects. Before release verify SCM revision, version, nodes, credentials and repository.

## 7. Cross-node artifacts and publication ownership

Use `stash/unstash` for temporary transfers of small or medium artifacts within one pipeline. Its lifetime follows the Jenkins build. Where a repository, artifact service or object store owns releases, let platforms use that protocol directly without a detour through an aggregation host.

Define these invariants.

- One producer per artifact.
- Disjoint temporary workspaces, final artifact directories and publication locations.
- Unique batch identity per build.
- A manifest containing version, timestamp in a consistent time zone, commit SHA, size, SHA-256 and final URL.
- Explicit links between SDK, symbols, manifest and other objects in the same batch.

Test object storage signing in the actual agent runtime. URI escaping varies across PowerShell and .NET versions. Implement the protocol’s RFC 3986 encoding explicitly. Use fixed vectors for `!'()*`, spaces, slashes and non-ASCII characters instead of assuming runtime defaults.

## 8. Failures, retries and recovery

### 8.1 Unknown trigger outcome

A timeout or 502 after a trigger can occur even if Jenkins received it. Reconcile the reserved ticket, queueId, job history and parameters. If uncertain, report unknown and avoid replaying a job with possible publication effects.

### 8.2 Partial publication

A release may have uploaded files, committed changes or updated external state before a later failure. A rerun leaves those effects in place. Before rerunning, follow these steps.

1. List completed external writes.
2. Determine idempotency, overwrite rules and whether a new batch is required.
3. Preserve evidence from the failed batch.
4. Obtain human confirmation for stages that cannot be replayed safely.
5. Usually allocate a new batch identity and retain the original record.

Use `export/plan/apply/verify` with a protected snapshot before updates. Treat a repair as a new change. Avoid automatic rollback without evidence.

## 9. Minimum acceptance matrix

| Layer | Required evidence |
|---|---|
| Controller | Core/JDK, identity, permissions, plugin activation and restart state |
| Connection | URL, context path, TLS CA, proxy/direct routing, authentication response |
| Node | Availability, labels, executors, remote root, agent Java, service environment |
| SCM | Credentials, branch/ref, final commit SHA, recursive submodules, Windows path lengths |
| Pipeline | Parallelism, failure propagation, timeout, concurrency safeguards, publication off by default |
| Build | Shared script entry point, platform tool versions, test results, reproducible inputs |
| Artifact | Producer, inventory, size, SHA-256, links between symbols, signatures and packages |
| Publication | URL or repository, manifest, batch identity, recovery after partial failure |
| Diagnosis | Ticket, queue/build mapping, bounded logs, JUnit, stage and artifact evidence |

Completion requires the target revision on the intended nodes, passing required tests and verifiable artifact identities and external effects. A zero exit or green status alone is insufficient.
