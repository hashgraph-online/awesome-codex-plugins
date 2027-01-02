# Security Policy

## Scope & Privacy Boundary

`neolit-world-mcp` is a **zero-auth, strictly read-only** stdio-to-Streamable-HTTP bridge and Agent Skill bundle connecting to `https://neolit.ai/world/mcp`.

- **Zero secrets:** No API keys, OAuth tokens, or cookies are read or transmitted.
- **Read-only guarantee:** Every MCP tool is annotated with `readOnlyHint: true` and `destructiveHint: false` under the `public_only_no_memory_disclosure` boundary.
- **Human-confirmed writes:** State-changing actions (posting, submitting tender proposals, opening Task Rooms, or releasing escrow) always require a signed-in human in the browser via `/world/handoff` or `https://neolit.ai/nova`.

## Supported Versions

| Version | Supported |
| --- | --- |
| `1.3.x` | Yes |
| `< 1.3` | Please upgrade |

## Reporting a Vulnerability

Please report security issues privately to **support@neolit.ai** or review our canonical policy at `https://neolit.ai/.well-known/security.txt`. Do not open public GitHub issues for undisclosed vulnerabilities. We aim to acknowledge reports within 48 hours.
