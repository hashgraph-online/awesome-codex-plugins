# Security Policy

## Reporting a Vulnerability

Please report security issues privately by emailing `hello@memhole.dev` instead of opening a public GitHub issue.

Include:
- The `memhole` version and operating system
- Steps to reproduce the issue
- Any relevant log snippets (with personal chat content or secrets removed)

We aim to acknowledge reports within 72 hours and ship a fix as quickly as possible.

## Local-First Model

`memhole` indexes and searches transcripts locally on your machine with SQLite (`memory.db`). It sends no telemetry, requires no account or API key, and only talks to the network when you explicitly download embedding models or configure the optional self-hosted sync server.
