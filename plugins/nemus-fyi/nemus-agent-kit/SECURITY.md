# Security policy

## Reporting a vulnerability

Email **hi@nemus.fyi** with "Security" in the subject. Include what you found, how to reproduce it, and what it affects. Please don't open a public issue for security reports.

We'll acknowledge your report, keep you updated while we work on it, and credit you when the fix ships if you'd like.

## Scope

- The hosted MCP server at `https://api.nemus.fyi/mcp`
- The Nemus app at `https://app.nemus.fyi`
- The files in this repository

This repository contains no code that runs on your machine: it's configuration that points your agent at the hosted server, plus skill instructions. Your agent signs in with OAuth and only sees what your Nemus account can see.
