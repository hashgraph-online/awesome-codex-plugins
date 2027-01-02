# Integrate a project with JOps for Jenkins

English | [简体中文](project-integration.zh-CN.md)

This guide separates the general Jenkins capabilities in `jops-for-jenkins` from project-owned build and release contracts. New agents and maintainers can start from the repositories without prior conversations.

## Choose the path for this task

Trace the relevant component from trigger to executor to recipient. Check project guidance, script callers, recent receipts and the target artifact. Stop when the evidence is sufficient. One repository may have several paths.

| Request and evidence | Path | First useful result |
|---|---|---|
| “Build it so I can try it.” A prototype has a local script and one developer machine. | Run or troubleshoot locally | Command, output path or first error. No CI setup |
| “Test every merge.” Current CI already has the dependencies and workers. | Extend that workflow | Minimal diff, merge gate and report access |
| “Send QA both packages nightly.” Private workers, controlled signing or shared retention are needed. No provider chosen. | Use JOps for design | Compare extending current CI with Jenkins ownership, access and isolation costs. No service install |
| “Is this fix in the package?” Jenkins built the artifact. | Read-only JOps checks | Actual checkout SHA, manifest and digest. Report gaps before considering a rebuild |
| “Last night's package never arrived.” Another provider checks code and hands off to Jenkins. | Trace the handoff | If no request left upstream, investigate there. With a queue receipt, use JOps to follow the run. For completed uploads, check the destination |
| “It fails only on the dedicated worker.” The stage runs on Jenkins. | Check worker and build evidence with JOps | Tool versions under the service identity, labels, environment differences and verification steps. See [maintenance](maintenance.md) |

Stay local when a script suffices. For shared execution, reuse a suitable existing CI. Use the live Jenkins path when the project already runs there or has chosen it after evaluation. Use an authorized connection for reads and confirm changes and triggers separately.

## Start with “Set up CI/CD for this repository”

Define the first result a user can verify. For a project already packaged by hand, start with a clean worker testing, building and archiving a specified revision. A tester should be able to download and verify the package. Decide deployment targets, approval and recovery separately.

| Starting point | Agent action | Acceptance |
|---|---|---|
| No CI or reliable local command | Read the README, lockfiles, build definitions, tests and scripts. When authorized, turn manual steps into an entry point that propagates failures. | Reproduce from a fresh directory. Report missing tools and specific blockers. |
| Working scripts, no pipeline | Reuse the scripts on one platform. Write a minimal Jenkinsfile and worker requirements. Without a controller, deliver proposed files and setup instructions. | Separate static checks from real worker runs. Locate reports and expected files. |
| Existing CI | Trace triggers, branches, agents and release switches. Preserve the provider and working path. Verify one small change first. | Show before and after, unchanged triggers and how to revert. Avoid two active publishers. |
| Packages ready for continuous delivery | Promote the same verified artifact to a test environment. Add health checks, approval and recovery. | Read back the deployed version and digest. Rehearse restoring the last good package. Plan data migration recovery separately. |

### Example with existing test and packaging scripts

Suppose the project has `ci/test` and `ci/package` producing `dist/app.zip`. Substitute verified project paths.

1. **Check the entry points.** Record the commit, toolchain and dependency versions. Start with a clean output directory. Separate uploads from packaging if coupled. Verify effects even when a flag says “test build”.
2. **Build the first path.** Pull requests check out, test and build without release credentials. Archive the package and manifest after checks on trusted branches. Collect test reports even on failure. Set timeouts and retention. Block delivery when a required package or test run is missing.
3. **Connect Jenkins.** Check the service identity, labels and tools. For a new single-branch job, use `job render-scm` with the versioned Jenkinsfile. Export existing jobs and review a minimal diff. Follow [operations](operations.md) to review, obtain approval, apply and read back. Check branch discovery before adding a webhook. Rendering XML does not validate checkout, credentials or scripts.
4. **Extend when needed.** Pin the same revision across platforms, isolate outputs and cache writes, and collect per-platform hashes. Serialize deployments to the same environment. Promote the verified package and retain the destination and receipt. Reconcile timeouts first. See [production practices](production-practices.md).
5. **Hand off.** Supply changed files, reproducible commands, run link, test count, artifact location and SHA-256. Include one controlled failure case such as a failing test blocking deployment. Mark unrun checks. Keep durable project instructions in the project.

For a design request, return stage dependencies, inputs, outputs, failure handling and the first acceptance case. Clarify the target, release scope or available infrastructure only when the repository leaves a material decision open.

## 1. Three sources of truth

| Owner | Maintain here | Keep elsewhere |
|---|---|---|
| JOps for Jenkins | Remote API, authentication, jobs, nodes, execution, diagnosis, safety and reusable multi-node practices | Internal addresses, real node paths, project package names and credential IDs |
| Organization infrastructure records | Controllers, nodes, labels, remote roots, tool versions, node variables, device state and verification time | Passwords, tokens, private keys, project pipeline details |
| Project repository | Jenkinsfile, scripts, parameter semantics, stage dependencies, artifacts, release contracts and credential IDs | Credential values and undocumented machine-local state |

Give each fact one owner. Elsewhere, link to it, note dependencies and record the last check. Typical precedence is target `Jenkinsfile` and scripts, live configuration, project documentation, then history.

## 2. Minimum project contract

The project’s `AGENTS.md` or equivalent should direct an agent to these details.

1. Reading order and precedence of CI sources.
2. Job name, Jenkinsfile location, SCM mode and node labels. Link to internal records for the controller address.
3. Parameters and safe defaults, especially for release, deployment, deletion and signing.
4. Each stage’s inputs, outputs, prerequisites, retry policy and cross-node artifact transfer.
5. Tool variables supplied by nodes. Define project directories, working copies and release context in jobs or Jenkinsfile.
6. Credential IDs, types, purpose and binding stages. Never document secret values.
7. Artifact revision, version, batch, checksums, archive and external destinations.
8. Static tests, prebuilds and production acceptance required after Jenkinsfile or script changes.
9. Recovery decisions for client interruption, offline nodes, failed builds and uploads followed by a failed commit.

Link operations, environment contracts and architecture decisions from one `AGENTS.md` entry. Avoid conflicting copies in READMEs, personal notes and job descriptions.

## 3. Environment variable scope

- Node variables describe reusable capabilities such as `JAVA_HOME`, `ANDROID_NDK_HOME` and versioned Unity or UE paths.
- Job or Jenkinsfile variables identify source roots, dedicated working copies, package output and release batches. Use a clear project prefix.
- Store passwords, keys, certificates and sensitive configuration in Credentials. Bind only in the stages that use them.
- Parameters capture per-run choices. Keep secrets out of them and verify versions against source.

Prefer the same variable name with platform-specific values on different nodes. Include versions when several coexist on one node. Avoid vague names like `win_project` and `mac_svn`.

## 4. Start a new session

1. Consult `SKILL.md` and follow the task route to authentication, operations, maintenance or production practices.
2. Read the project’s `AGENTS.md` and CI entry point. Check the branch and local changes.
3. Read the target Jenkinsfile and invoked scripts. Avoid relying on screenshots or memory.
4. Use [run find](operations.md) for a known job’s visible history, parameter names, queue and active builds. Go straight to inspect or diagnose for a known number. Query connections, nodes and configuration only for missing evidence.
5. Check paths, tool variables and verification dates against infrastructure records. Timestamp live observations.
6. Before a change or trigger, identify external effects and follow `inspect -> plan -> confirm -> apply -> re-fetch -> verify`.

See [authentication](authentication.md) for Windows and direct connection examples.

## 5. Keep records current

| Change | Update |
|---|---|
| JOps commands, authentication or safety | Repository `SKILL.md`, relevant `docs/`, tools and tests |
| Controller, node, tools or node variables | Organization infrastructure records and verification date |
| Project parameters, stages, scripts, artifacts or releases | Jenkinsfile, scripts, project CI documentation and contract tests |
| Live SCM branch, disablement or permissions | Jenkins configuration source. Record only the observed result and time in project docs |

Verify migrations by reading back live configuration and testing the target revision according to risk. For release jobs, also verify final artifacts, checksums and all external writes.
