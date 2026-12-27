# Jenkins authentication

English | [简体中文](authentication.zh-CN.md)

Setup is for the user or administrator outside the plugin. Agents use only an approved existing profile or configured DPAPI launcher. Avoid overriding the controller, account or CA associated with environment credentials. The launcher rejects forwarded connection overrides.

Prefer HTTPS and a Jenkins username with an [API token](https://www.jenkins.io/doc/book/system-administration/authenticating-scripted-clients/). The user determines access. The protected file stores a credential. Its filename cannot identify the secret type. Reuse an approved identity with the required permissions. Creating, rotating or revoking tokens requires approval.

## Named profiles

Use [first setup](distribution.md) to create a controller profile. Each private JSON file stores the URL, username, token file path, optional CA path and direct route preference. Select one with `--profile NAME` or `JOPS_PROFILE`. The flag wins. Profiles ignore ambient Jenkins credentials and reject endpoint, user, secret, CA and proxy flag overrides. To change hosts, create another profile. For token rotation keep the protected path stable. `connection inspect` reads routing settings without opening the token file. `doctor` verifies identity, controller API and optional job read access, leaving write access unknown.

## Windows DPAPI

For node registration with an approved Java runtime and controller-matched CLI, the [official CLI adapter](node-registration.md#windows-reuse-the-jops-identity) uses this same connection. It does not need a second token or an exported credential. Ordinary Remote API commands do not require Java.

Use a protected `PSCredential` containing the Jenkins username and API token. With approval, provision it once from the user’s Security page. Enter the token at the secure prompt in `Get-Credential` and pipe to `Export-Clixml` at a new private path. DPAPI normally restricts decryption to that Windows user and machine. Reprovision for a different host or account. Keep private files out of Git.

Use `%APPDATA%\JOps\jenkins-connection.psd1` or `JOPS_CONFIG_DIR` with the same filename. Source checkouts also support the previous `.local/jenkins-connection.psd1` as a fallback. Use the CLI directly for named profiles. Keep this launcher separate.

```powershell
@{
    JenkinsUrl = 'https://jenkins.example.com/'
    TokenCredentialPath = 'C:\private\jenkins-token.credential.xml'
}
```

```powershell
tools/invoke-jops.ps1 -- auth check team/app
tools/invoke-jops.ps1 -- connection test
```

- Source order is explicit `-TokenCredentialPath` or `-CredentialPath`, then `JENKINS_TOKEN_CREDENTIAL_PATH` or `JENKINS_CREDENTIAL_PATH`, then the connection file. At the same level prefer the token. Two explicit paths conflict. Source mode without a config override retains the legacy default `.local/jenkins-admin.credential.xml`. A configured but missing or rejected token never causes a password retry.
- The launcher passes the secret temporarily through `JENKINS_TOKEN` or legacy `JENKINS_AUTH_SECRET` and restores the environment after each invocation. No session or crumb persists. Omit the standalone `--` with `pwsh -File` or `powershell -File`. Relative outputs resolve from the caller’s directory.
- The DPAPI launcher selects `bin/windows-<arch>/jops.exe` in the GitHub plugin and `bin/jops.exe` in local ZIPs. Source checkouts cache binaries in `%LOCALAPPDATA%\JOps\cache\build` by source, module files, Go toolchain and build options. It serializes builds and rechecks SHA-256 before reuse. This detects corruption only. Keep the directory trusted. Use `-Verbose` to see hit/miss. No credential is needed for offline `job diff`.

## Direct CLI

```sh
jops auth check --url https://jenkins.example.com/ --user ci-agent --token-file /private/jenkins-token team/app
```

Set `JENKINS_URL` and `JENKINS_USER` to omit those flags. Use `JENKINS_TOKEN` from a protected environment as an alternative to the file. Existing `--auth-secret-file` and `JENKINS_AUTH_SECRET` still accept tokens or a password if the controller permits Remote API password authentication. Choose one source. A file overrides the environment. Two file flags or differing secret variables are rejected. Never print or compare secrets, include them in URLs, commands, plans, logs or fixtures, or automate web login.

## Check access

`auth check [JOB]` verifies the identity and optionally checks job and config readability. `connection test` adds controller API access, version when known and TLS/route information. `writeAccess` stays unknown. Use `connection inspect` for offline proxy diagnosis and `--no-proxy` only on approved direct routes.

Use `--ca-file` or `JENKINS_CA_FILE` for a trusted private CA PEM. Keep TLS verification enabled.

Each client sends Basic authentication on the first request. API tokens normally bypass [CSRF crumbs](https://www.jenkins.io/doc/book/security/csrf-protection/). Only an explicit `No valid crumb was included in the request` response causes a cookie and crumb fetch and a single retry. Investigate other 403 responses without replaying the write.
