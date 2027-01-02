# Security policy

## Reporting a vulnerability

Please report security problems privately through GitHub: on https://github.com/nri99/ruvo, open the
**Security** tab and choose **Report a vulnerability**. Don't open a public issue for them.

Include what you found, how to reproduce it, and what it lets someone do. Once a fix is released, the report
can be made public, crediting you if you like.

## What counts

Ruvo runs AI agents on your own PC, so the boundaries it promises matter most:

- the sign-in in front of the web app and its API;
- the command gate (`server/safety.js`), also as the Ruvo Guard plugin for Claude Code and Codex: a
  destructive command it lets through without asking is a bug worth reporting;
- approvals before an agent sends, pays or books;
- prompt injection: a web page, file or tool result that makes an agent act against what you asked;
- keys and tokens (`server/keystore.js`): anything that lets an agent or a page read them;
- anything that sends your data to a cloud model or another service without your consent.

## Supported versions

Only the latest release and the `main` branch get fixes.
