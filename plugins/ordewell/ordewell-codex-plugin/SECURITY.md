# Security Policy

## Reporting a vulnerability

**Please do not open a public issue.**

Report privately through GitHub's
[Security Advisories](https://github.com/ordewell/ordewell/security/advisories/new)
of the Ordewell repository, and say that it concerns the Codex plugin. That gives
us a private thread and a CVE if one is warranted.

You can expect:

- An acknowledgement within **3 working days**.
- An assessment, with a fix or a rejection and the reasoning, within **14 days**.
- Credit in the advisory and the release notes, unless you'd rather not be named.

Please give us a reasonable window to ship a fix before disclosing publicly.

## Supported versions

Only the latest released version of the plugin is supported.

## Scope

This plugin is two skills: text instructions, with no hooks, no MCP server and
no code of its own. It drives the separately installed `ordewell` command-line
tool, and Codex asks you to approve each `ordewell` command it runs outside the
sandbox. Instructions that would make a skill run something you were not asked
to approve are in scope. Vulnerabilities in the `ordewell` tool itself belong in
[its security policy](https://github.com/ordewell/ordewell/blob/main/SECURITY.md).
