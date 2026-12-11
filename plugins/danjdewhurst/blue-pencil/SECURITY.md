# Security Policy

## Supported Versions

The latest release tag on the `main` branch is supported. Older tags are
supported on a best-effort basis. Please upgrade and confirm the issue
reproduces on `main` before you report it.

## Reporting a Vulnerability

Please report vulnerabilities privately via
[GitHub Security Advisories](https://github.com/danjdewhurst/blue-pencil/security/advisories/new)
rather than opening a public issue.

Include, where possible:

- A description of the vulnerability and its impact
- Steps to reproduce or a proof of concept
- The commit or version you tested against

You can expect an initial response within 7 days. If the issue is
confirmed, a fix will be released as soon as practical and credited in
the release notes unless you prefer to remain anonymous. Please allow up
to 90 days of coordinated disclosure before publishing details, and let
us know if you are working to a shorter deadline.

## Safe Harbor

Good-faith security research against this repository is welcome: we will
not pursue legal action against researchers who follow this policy, avoid
harming users or disrupting services, and give us a chance to fix
confirmed issues before disclosing them.

## Scope

This policy covers the skill and its script (`skills/`), the repository
scripts (`scripts/`, `evals/`), the release workflow (`.github/`), and the
plugin manifests (`plugin.json`, `gemini-extension.json`,
`.claude-plugin/`, `.cursor-plugin/`, `.agents/plugins/`).
