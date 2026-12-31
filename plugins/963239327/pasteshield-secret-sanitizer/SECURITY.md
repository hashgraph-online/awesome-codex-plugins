# Security policy

## Supported versions

Only the latest release gets security fixes. That covers every surface built from this repository: the VS Code / Open VSX extension, the `pasteshield` npm package (CLI, MCP server and agent hooks), the `.mcpb` bundle, the agent plugins and the browser extension.

| Version | Supported |
| --- | --- |
| Latest 1.x release | ✅ |
| Older releases | ❌ (update first) |

## Reporting a vulnerability

Report privately through GitHub: **[Report a vulnerability](https://github.com/963239327/pasteshield-secret-sanitizer/security/advisories/new)** (Security tab → Advisories). Please don't open a public issue for:

- a bypass that lets a secret PasteShield claims to mask reach an AI tool, chat page or agent unmasked;
- restored real values written somewhere they shouldn't go, or vault/mapping contents exposed to another process, page or extension;
- code execution, path traversal outside the workspace root, or privilege problems in the CLI, MCP server, hooks or extensions.

Include the affected surface and version, steps to reproduce and what you expected. **Use fake keys only**; never send a real credential.

A secret format we don't detect yet is not a vulnerability: open a normal issue with a made-up sample.

## What happens next

We aim to acknowledge a report within 7 days, agree on a fix and disclosure date with you, release the fix in the next version and credit you in the advisory unless you prefer otherwise. PasteShield runs locally and sends no telemetry, so there is no server-side data to report on.
