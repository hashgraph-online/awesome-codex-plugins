# Security Policy

## Reporting a vulnerability

Do not open a public GitHub issue for a security report. Email support@claap.io and say that your message is a security report.

This applies to Claap, the hosted Claap MCP server (`https://api.claap.io/mcp`) and this plugin.

Claap publishes its security practices in its trust center: https://trust.claap.io

## Scope of this repository

This repository only contains plugin manifests and configuration. It holds no secrets and runs no code: the plugin points your AI client to the hosted Claap MCP server, and you sign in with OAuth (or an API key you provide in your own client configuration).
