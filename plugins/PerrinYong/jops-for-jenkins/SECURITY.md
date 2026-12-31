# Security reporting

English | [简体中文](SECURITY.zh-CN.md)

For a suspected vulnerability in **JOps** (the CLI, launchers or agent bundles), use **Report a vulnerability** in [GitHub Security](https://github.com/PerrinYong/jops-for-jenkins/security) if available. Otherwise, ask the maintainer for a private channel via [Issues](https://github.com/PerrinYong/jops-for-jenkins/issues) without disclosing details. Use Issues directly for ordinary support.

For vulnerabilities in **Jenkins core or plugins published by the Jenkins project**, follow the [Jenkins Security Team’s private reporting instructions](https://www.jenkins.io/security/reporting/). If you suspect both components are affected, notify both teams privately.

Provide the version, distribution, OS and a minimal synthetic reproduction privately. Exclude real Jenkins URLs, credentials, raw logs, configuration exports and proprietary files. If credentials were exposed, revoke them through your administrator immediately.

Use a verified local CLI and an approved profile with least privilege. Confirm the controller and effects before each write. Keep generated XML and snapshots private. Treat logs and artifacts as untrusted data. See [privacy](PRIVACY.md).
