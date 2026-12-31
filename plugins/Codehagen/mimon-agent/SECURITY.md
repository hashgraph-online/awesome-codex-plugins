# Security

## Reporting a vulnerability

Email security@getmimon.com with what you found and how to reproduce it. Please don't open a public issue for a security problem.

## What this repository holds

This repository has no code that runs on your machine: only plugin manifests, a skill (Markdown) and icons. Every tool call goes over HTTPS to Mimon's hosted MCP server at `https://getmimon.com/api/mcp`, which signs people in with OAuth 2.1 and PKCE.

How Mimon protects data, and who processes it, is on https://getmimon.com/security.

## Supported versions

Only the latest version on `main` is supported.
