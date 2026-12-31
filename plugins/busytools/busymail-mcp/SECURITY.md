# Security policy

Busymail connects to your email accounts over IMAP and SMTP, stores your mail, and lets scoped
tokens give AI clients access to it. This repository publishes the client-side pieces: the
connection script served at busymail.app/mcp-shim and the plugin packages for Claude Code, Codex,
Cursor, VS Code and other MCP clients. It stores no mail and holds no accounts. A bug in the shim or
the plugin packages can expose somebody's mailbox, so we want to hear about it.

Last updated: 23 December 2026.

## Reporting a vulnerability

Email security@busymail.app with the issue and how to reproduce it.

That is a dedicated alias for security reports, and it forwards into the same monitored mailbox the
team reads. A report sent to it arrives under its own address rather than mixed in with support mail.
It is still not a private queue of its own, which is worth knowing if what you are sending is
time-sensitive.

Include what you can of:

- what the issue is, and what an attacker gets out of it
- the steps to reproduce it, or a proof of concept
- the URL, endpoint, or app you tested against
- how you would like to be credited, or say that you would rather not be

Testing against an account and mailbox you own is fine. Do not test against anyone else's account or
mail, and do not read, change, or delete data that is not yours.

If you want to send something sensitive, ask us first and we will work out how.

## What is in scope

- The connection script in this repository (`mcp-shim.mjs`), the copy served at
  busymail.app/mcp-shim, and the files it reads and writes on your machine.
- The plugin packages in this repository, their manifests, and the install instructions in the
  README.
- The Busymail service these connect to, at busymail.app: the MCP endpoint at busymail.app/mcp,
  the tokens that authenticate it, and how Busymail handles IMAP and SMTP credentials.

## What is not in scope

- **Services we do not control.** The AI clients that load the plugin packages (Claude Code, Codex,
  Cursor, VS Code and other MCP clients), the host and edge providers behind busymail.app (Railway,
  Cloudflare), and any other third-party service run their own security programmes, and the vendor
  is who can fix an issue in one of them. We still want to hear from you if our use of one of them
  is what makes it exploitable.
- **A dependency's CVE with no reachable path in our code.** This repository declares no
  dependencies (the shim uses only Node.js built-in modules), so published advisories against the
  runtime or a dependency do not reach us automatically. A report that only repeats one is still
  read, but what helps is naming the code path in the shim or the plugin packages that reaches the
  vulnerable code, and why it is exploitable there.
- **A device or account that is already compromised.** Someone with your unlocked device, a
  malicious extension already installed in your browser, or your password already in hand is not a
  vulnerability in Busymail.

## What happens after you report

We are a small team. The person who reads this inbox is the person who investigates.

- We aim to acknowledge your report within a few days, and to tell you when we have finished
  assessing it.
- We will tell you what we found, including when we conclude that something is not exploitable.
- We will fix what needs fixing, and tell you when the fix is live.
- We will credit you in the release notes if you want that, and leave you out if you do not.

Please give us a reasonable window to fix an issue before you publish it. If we have gone quiet on
you, publishing is a fair call to make.

## No bug bounty

There is no bug bounty. We do not pay for reports, and we cannot offer a reward. We will still read
your report, act on it, and credit you if you want the credit.

## Safe harbour

If you research this service in good faith, we will not pursue you legally or report you to law
enforcement over it. Good faith means testing only accounts and data you own or are authorised to
use, keeping out of other people's mail, not degrading or disrupting the service, not using social
engineering against our users or our staff, and giving us a reasonable chance to fix an issue before
you publish it. This does not extend to anyone else's service.

If you come across another user's data by accident while testing, that does not put you outside this
policy, provided that you stop, do not copy or keep any of it, and report it to us.

Research that meets that definition is authorised by this policy. Where the Terms & Conditions would
otherwise restrict it, this policy is the authorisation for that research, and nothing else in the
Terms & Conditions is relaxed.

Busymail is operated by Sphere Consulting Group LLC, a Wyoming limited liability company.
