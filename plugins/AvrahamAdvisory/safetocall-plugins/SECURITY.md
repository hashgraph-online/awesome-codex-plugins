# Security policy

Please report security problems **privately** through GitHub: open the **Security** tab of
[AvrahamAdvisory/safetocall-plugins](https://github.com/AvrahamAdvisory/safetocall-plugins/security/advisories/new) and choose
"Report a vulnerability". Do not open a public issue for a vulnerability.

In scope: the code in this repository (the Claude Code plugin, its MCP config and the skill). Problems in the SafeToCall service itself (https://safetocall.xyz) can
be reported the same way.

SafeToCall is a read-only check: no code here signs or sends transactions. Its verdicts are `no_flags_found`,
`caution` or `stop`; `no_flags_found` is not a safety guarantee, so a contract that later turns out to be malicious
is not by itself a vulnerability in this code.

Supported versions: the latest release.
