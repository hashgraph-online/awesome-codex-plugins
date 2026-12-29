# Inbound node registration and official CLI troubleshooting

English | [简体中文](node-registration.zh-CN.md)

**Choose the interface first.** For jobs, queues, builds, logs and artifacts, use the [JOps Remote API workflows](agent-playbook.md). The official `jenkins-cli.jar` administers the controller. It is neither a remote shell nor the worker's `agent.jar`.

1. Existing node: `jops node doctor worker-1`, then `node inspect worker-1` if needed. Check the exact name, visibility, labels and offline reason. Absence may reflect permissions. Never recreate an offline node.
2. New node: if JCasC owns nodes, merge into the [existing configuration](maintenance.md). Otherwise an administrator can use **Manage Jenkins → Nodes** without exposing a public CLI. Read the next section only for repeatable CLI registration.
3. Host provisioning: identify the actual caller. A deploy worker's file transfers do not prove laptop access or service installation rights. Check privileges, capacity, Git access and host keys through an approved management route. Prepare a dedicated unprivileged account, directory and toolchain. Labels do not isolate credentials.

## Choose a worker operation

| Need | Use | Stop condition |
|---|---|---|
| Queue, labels, executor status | `jops queue list`, `jops node doctor worker-1` | No shell needed. These commands cannot verify OS capacity or tool versions. |
| Repeatable OS or toolchain check | Use an existing approved diagnostic job pinned to the exact worker. Preflight, confirm the side effects, trigger once, then inspect the [run receipt](agent-playbook.md). | No job? Use approved host management instead. Do not invent a `node exec` command or silently create a job. |
| One-off command without a job, interactive shell, bootstrap or offline recovery | Use the organization's SSH, WinRM or bastion access with verified host identity. | No approved access? Report the missing route or permission, not a missing password. Never copy credentials out of another worker. |
| Exceptional Jenkins administration | [Script Console](https://www.jenkins.io/doc/book/managing/script-console/) is privileged Groovy, not a terminal. Follow the [safety rules](safety.md). | Never use it as a fallback for missing access. Do not enable SSH services or install terminal plugins for routine checks. |

Before a host check, record the caller, target, service identity, approved operation and time limit. Prefer versioned allowlisted checks, no free-form command parameters. Collect bounded, sanitized output, exit status and duration. Check service health before and after mutations. A Jenkins CLI SSH connection is to the controller, not a shell on the worker. An existing deployment path is a candidate for approved host checks, not proof of admin rights.

## New nodes only: draft offline, approve, read back

```sh
jops node render --remote-fs /srv/ci/worker-1 --out desired.xml worker-1
```

Writes a new file and reports SHA-256. No network, Java or secrets. Fixed permanent inbound node, WebSocket, same-name label, EXCLUSIVE, one executor. Precreate its work directory. Use 1–128 ASCII letters, digits, underscores or hyphens starting with a letter or digit. Supply a dedicated absolute path (Windows drive paths supported), without variables, filesystem roots or trailing separators. Never replace existing settings with a template.

### One connection, approved tools only

`node list`, `inspect` and `doctor` use the Remote API. Rendering and preview are offline. Only creation with `--apply`, export and verification need the controller-matched Jenkins CLI. They reuse the selected profile or Windows connection. No extra credential, host installation, remote shell or automatic fallback.

Run `jops node tools` to check both pins offline. If absent, an administrator can prepare a manifest with independently approved local files and SHA-256 values. No PATH lookup, download, execution or trust on first use. Use the controller's own `jnlpJars/jenkins-cli.jar`. Protect Java, its runtime directory, the JAR and the config from untrusted writers. Use HTTPS (HTTP only for local fixtures); recheck after upgrades.

Use an existing profile or DPAPI connection for the URL. If configured, preparation checks Java under `JAVA_HOME` and `jenkins-cli.jar` next to the new manifest. Override with `--java` and `--jar` only during preparation. Both trusted hashes are still required.

```sh
jops node tools --profile ci --java-sha256 "$JAVA_SHA256" --jar-sha256 "$CLI_SHA256" --out jenkins-cli-tools.json
```

Place this new file under the same protected JOps configuration root as `profiles/` (or `JOPS_CONFIG_DIR`), not the project. Configure `--transport http` only for confirmed duplex HTTP support; default is WebSocket. Java uses its own trust store and direct transport; an API custom CA is rejected, not silently ignored. Use a separate protected configuration root for another controller.

```sh
jops node create --file desired.xml worker-1
# Only with explicit approval for this NEW node:
jops node create --file desired.xml worker-1 --apply
jops node verify --remote-fs /srv/ci/worker-1 worker-1
jops node doctor worker-1
```

`--file` accepts only the unchanged render template (LF/CRLF); JOps regenerates it instead of forwarding XML. Or use `--remote-fs PATH` directly. Creation returns `verified` only after readback. If uncertain, verify against the approved draft before any retry. Bare `node verify NAME` checks the template using the reported root, not your intended path or connectivity. For authorized private export use `node export --out NEW.xml --sensitive-output NAME`; the receipt includes only metadata and a hash. Never use an export as an update template.

### Windows: reuse the JOps identity

The DPAPI launcher accepts the JSON file beside the connection. For compatibility it gives priority to the existing PSD1 file. An administrator places a **non-secret** `jenkins-cli-tools.psd1` beside the approved `jenkins-connection.psd1`. Pin a trusted Java installation, the official JAR from that same controller, their verified hashes and the exact HTTPS URL. Protect the tool and configuration directories against untrusted writers; do not use an untrusted workspace. Reverify after upgrades.

```powershell
@{
    JenkinsUrl = 'https://jenkins.example.com/jenkins/'
    Java = 'C:\Trusted\jdk-21\bin\java.exe'
    JavaSHA256 = '<verified java.exe SHA-256>'
    Jar = 'C:\Trusted\jenkins-cli.jar'
    JarSHA256 = '<verified jenkins-cli.jar SHA-256>'
    Transport = 'webSocket'
}
```

Use the same commands, e.g. `tools/invoke-jops.ps1 -- node verify worker-1`. Legacy `official who-am-i`, `official create-node` and `official get-node` remain for compatibility only; legacy get verifies, not exports, and legacy create retains `accepted`. No arbitrary XML or JVM arguments.

### Standalone official CLI

These POSIX examples are for an **administrator** in a new protected directory. Use the same controller's `jnlpJars/jenkins-cli.jar`, compatible Java, an approved URL including its context path, and a protected admin-provisioned auth file. Never extract JOps credentials. Consult instance help and confirm the node does not exist. Verify identity, write permission, configuration ownership and approval before creation.

```sh
jcli() { java -jar jenkins-cli.jar -s "$JENKINS_URL" -auth "@$AUTH_FILE" -webSocket "$@"; }
jcli help create-node
jcli help get-node
```

Serialize writes. Check each result independently. If submission is uncertain, only read back; do not retry blindly.

```sh
jcli create-node worker-1 < desired.xml
```

```sh
umask 077
set -C
jcli get-node worker-1 > actual.xml && jops job diff desired.xml actual.xml
```

`job diff` compares XML structure offline, including XStream XML 1.1 declarations. Review changes, not just exit status or byte digests. For an existing node preserve the original private export, edit minimally, recheck drift before writing, obtain separate approval and consult `help update-node`. Do not use UI internals as write APIs.

Start the agent per [maintenance](maintenance.md), then confirm online status. Run an approved non-publishing smoke test pinned to the worker. Verify actual node, tools and workspace. **Registration does not mean online.**

## Only for transport failures

| Evidence | Next check |
|---|---|
| API works, CLI WebSocket 400 | Distinguish CLI `cli/ws` from agent `wsagents/`. If the backend expects WS, check HTTP/1.1, Upgrade and Connection forwarding for that path and proxy logs. Status alone cannot establish cause. |
| Empty CLI `-http` response | Time download, upload and close privately with read-only `help get-node` and `-logger FINE`. Both POSTs must overlap. Check request/response buffering and server duplex timeout. About 15 seconds is a clue only. Never auto-replay writes over another transport. |
| 401/403 or login HTML | Check identity, permissions, context path and Origin. Do not weaken TLS, authentication or proxy protections. |

Prefer existing management access. Do not expose a new port for one registration. See [CLI](https://www.jenkins.io/doc/book/managing/cli/) and [Nginx](https://www.jenkins.io/doc/book/system-administration/reverse-proxy-configuration-with-jenkins/reverse-proxy-configuration-nginx/).
