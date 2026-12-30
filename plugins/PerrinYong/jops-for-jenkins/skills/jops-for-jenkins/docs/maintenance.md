# Maintain Jenkins CI/CD on demand

English | [简体中文](maintenance.zh-CN.md)

Complete one verifiable maintenance change. Stop watching when the task ends. Collect new evidence, investigate and iterate when a problem occurs.

## Find the configuration owner

| Task | Change | Verify |
|---|---|---|
| Install or upgrade controller | Existing Docker, Helm, systemd or Windows service definition and plugin inventory | Core, JDK and plugin versions, authentication, backup recovery |
| Create a node | JCasC `nodes` or official CLI where JCasC is absent | Node settings, connection, actual executor |
| Install node tools | Host SSH, WinRM or software management definitions | Versions as the Jenkins service identity |
| Global or node environment | JCasC `globalNodeProperties` or node properties | Selected non-secret values in a build on the named node |
| Job environment | Jenkinsfile `environment`, `withEnv` or parameters | Actual values and scope |
| Create or modify pipeline | Jenkinsfile in SCM or inline job XML | Readback, controlled run, tests and artifacts |
| Orchestrate jobs | Jenkinsfile `stage`, `parallel`, `build` | Result propagation, timeout and executor use |
| Investigate failure | Evidence from the known job/build | Specific error and rerun after repair |

Record the instance, deployment method, configuration source, plugins and authorization. Mark unreadable state unknown. Avoid introducing a competing source of configuration.

## Install and upgrade

1. Match the existing deployment to an [official installation method](https://www.jenkins.io/doc/book/installing/). Install on the host before the Jenkins HTTP API is available.
2. Pin Jenkins LTS, a supported JDK and plugin versions. Verify official checksums. Delegate dependency resolution to the [official installer](https://github.com/jenkinsci/plugin-installation-manager-tool).
3. Bind a new instance to loopback until identity, authorization, TLS ingress, protected JENKINS_HOME, backups and restoration tests are ready. Never deploy an unauthenticated test fixture to production.
4. Set controller executors to zero. Use independent build nodes. Before adopting JCasC, save the original configuration and security recovery instructions.
5. Read the [LTS upgrade guide](https://www.jenkins.io/doc/upgrade-guide/). Load configuration and run a representative pipeline in isolation. Keep applying security updates to pinned installations.
6. After an approved deployment change, run `jops discover`, `plugin inventory` and a smoke build verified to have no release effects.

`tests/e2e/test-real-jenkins.ps1 -WithPlugins` tests this process in isolation. Its installation steps and plugin lock are specific to the fixture.

## Create, connect and configure nodes

[controller-node.yaml](../examples/controller-node.yaml) covers controller executors, global variables and one inbound node. **It omits identity and authorization.** Complete those settings before deploying.

Provide `CI_SITE`, `BUILD_NODE_NAME`, `BUILD_NODE_ROOT`, `BUILD_NODE_LABELS` and `BUILD_JAVA_HOME` through the controller deployment environment or Secret Source. Paths refer to the agent host. JAVA_HOME points to an existing installation.

Merge required fields into the existing JCasC source. Preserve other `nodes` and property entries. Avoid replacing lists or introducing conflicting YAML. `jcasc check --file desired.yaml` is instance-specific. Plugins may have side effects. Keep backups and verify after deployment.

After approval, use the existing deployment system. JCasC-managed instances can use the [official reload CLI](https://github.com/jenkinsci/configuration-as-code-plugin/blob/master/docs/features/configurationReload.md).

```sh
# User-provided private auth-file contains username:API-token. Never print it.
java -jar jenkins-cli.jar -s "$JENKINS_URL" -auth @/private/auth-file help reload-jcasc-configuration
# The following command writes to Jenkins. Obtain explicit approval first.
java -jar jenkins-cli.jar -s "$JENKINS_URL" -auth @/private/auth-file reload-jcasc-configuration
```

Without JCasC, consult the instance CLI's `help get-node`, `help create-node` and `help update-node`. Use private XML files or stdin. Export, review, confirm, update and read back. Avoid assuming `computer/.../config.xml` is a stable write API. Serialize writes because the official CLI lacks the SHA drift checks in JOps.

On the node, get `jnlpJars/agent.jar` from the same controller and start it under the service account. [Official Remoting instructions](https://github.com/jenkinsci/remoting/blob/master/docs/inbound-agent.md) support reading the connection secret from a file.

```sh
java -jar agent.jar -url "$JENKINS_URL" -name build-01 \
  -secret @/private/agent-secret -webSocket -workDir /srv/jenkins-agent
```

On Windows adapt paths and PowerShell variables. Obtain the secret through the authorized process. Never extract it automatically via Script Console. Examples grant no permission to access real credentials. WebSocket usually avoids another inbound TCP port. Verify reverse proxy support.

Check availability, labels and executors with `jops node inspect build-01`, then smoke-test the node. After PATH or tool changes, check the service identity and environment separately from an interactive shell. Inspect only required variables. Avoid complete `printenv` or `set` dumps and credential probing.

## Create jobs and maintain pipelines

Prefer the existing SCM Jenkinsfile. Preserve SCM-backed job types. To create a small inline pipeline, use the following workflow.

```sh
jops job render --file Jenkinsfile --out desired.xml
jops job plan --create --file desired.xml --out plan.json team/app
# Review the plan and obtain approval first. The parent folder must exist.
jops job apply --apply --file plan.json
```

`render` handles UTF-8, XML escaping and sandbox wrapping. It cannot validate Groovy, approve scripts or install plugins. Store XML privately because source code may contain sensitive data. On `verification-required`, review normalization differences. HTTP 201 alone cannot establish a verified creation.

For new Pipeline-from-SCM jobs, render constrained GitSCM XML and follow the same plan/apply/verify cycle.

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
```

`render-scm` operates offline. It does not test credentials, install Git or Pipeline plugins, or create parent folders. Record the final commit SHA. Check permission scope before using parent credentials for private submodules. Preserve unknown fields on existing SCM jobs.

Export existing XML privately, edit a copy, preserve unknown plugin fields, run `job plan`, obtain confirmation, use `job apply --snapshot` and verify readback. Preserve existing SCM, triggers and properties.

Adapt [maintenance.Jenkinsfile](../examples/maintenance.Jenkinsfile) for a smoke test. It selects a node, checks global and node variables, uses job-level `withEnv`, runs Java and produces JUnit and an artifact. Replace labels and commands. It performs no checkout, installation, signing or deployment. Set `failCheck` to true in a copy to verify failure evidence, then restore false.

## Orchestrate jobs

[orchestrate.Jenkinsfile](../examples/orchestrate.Jenkinsfile) packages after parallel checks, propagates failures with `propagate: true` and enforces an overall timeout. First verify `pipeline-build-step`, downstream parameters and side effects.

Both checks and packaging must share an immutable revision or verified artifact set. Avoid independent checkouts of moving branch tips. Pass a commit SHA or artifact identity through actual downstream parameters. The template assumes no parameter names. Require SUCCESS. Reject UNSTABLE.

Release the upstream `node` executor while waiting for downstream work to avoid starvation on a single executor. Confirm example job names before triggering. Retain approval and access rules for deployment, signing and release.

## Execute, investigate and repair

For a known failure go directly to `jops run diagnose team/app 128`. Distinguish queue delays, offline nodes, configuration errors, missing tools, failed tests and failed publication before selecting the layer to change.

See the [agent playbook](agent-playbook.md) for triggers, tracking, recovery and delivery.

Fix code and tests in the project repository, environments and nodes in JCasC or host deployment, and job behavior in Jenkinsfile or job XML. Save before and after evidence. Close the task only when the new target run succeeds and the environment and artifacts match expectations.
