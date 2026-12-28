# Security

## Reporting a vulnerability

Email support@screenhawk.dev with "Security" in the subject. Please don't open a public issue for a security problem.
Tell us what you found, how to reproduce it, and which file or endpoint it concerns. We reply to every report and
tell you when it is fixed.

## What this repository contains

Manifests, a skill (`skills/screenhawk/`) and images. Nothing here runs code on your machine: every manifest points
the agent at one remote MCP server, `https://screenhawk.dev/mcp` (Streamable HTTP), and declares no local command.

## Sign-in and data

No manifest holds a token or key. Each client signs in over OAuth in the browser on first use, and the sign-in token
stays in that client. What the server stores about an account is set out at https://screenhawk.dev/privacy.
