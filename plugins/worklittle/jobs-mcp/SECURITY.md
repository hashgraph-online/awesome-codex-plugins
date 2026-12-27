# Security Policy

## Reporting a vulnerability

Email security@worklittle.com with what you found, how to reproduce it and what it affects. Please do not open a public issue for a security problem.

We reply within 3 business days, keep you updated while we fix it, and credit you when it ships if you want.

## Scope

- This repository: client manifests, setup files and agent skills for the Worklittle MCP server.
- The hosted MCP server at `https://mcp.worklittle.com/` and the API at `https://api.worklittle.com`.

## What this repository holds

- No keys, tokens or other secrets. The MCP config points at the hosted server and sends no credentials.
- No install scripts or local commands. The plugin runs nothing on your machine.
- Skills are plain Markdown instructions for the agent.

## How access works

- Signed-out calls read public job data only.
- Account tools act for one person, through OAuth or a Worklittle API key the person creates. The person can sign out with `logout_connected_account` or revoke keys in [Settings](https://worklittle.com/settings).
- `apply_for_job` submits a real application, so agents confirm the job with the person first. Every tool carries `readOnlyHint` and `destructiveHint` annotations.

## Supported versions

Only the latest release of this repository and the live hosted server get fixes. Update to the latest version to stay covered.
