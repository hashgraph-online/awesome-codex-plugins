# Security policy

## Reporting a vulnerability

Please report security problems privately, not in a public issue:

- GitHub: **Security → Report a vulnerability** on this repository (private advisory), or
- email **vincent@aiforge.uk** with "NeoCore security" in the subject.

You'll get a reply within 3 working days. Please include the version (`neocore --version`), what you did, and what happened. We'll agree a disclosure date with you once a fix is ready, and credit you unless you'd rather not be named.

## Supported versions

Only the latest release on PyPI (`neocore-memory`) gets security fixes. `neocore` updates itself to it automatically unless you turned that off.

## Scope

NeoCore runs on your own machine or your own memory server. Of particular interest:

- memory from one scope, project or revoked message reaching a recall it shouldn't;
- text that survives `neocore forget`;
- the hooks or MCP server running commands or reading files they shouldn't;
- secrets (API keys, tokens) being stored, recalled or passed to child processes.
