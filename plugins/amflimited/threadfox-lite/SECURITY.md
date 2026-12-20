# Security and privacy

## What ThreadFox Lite does on your computer

- It is read-only. Its tools read Reddit pages and JSON (community rules, listings, your own account's posts); none of
  them posts, comments, votes or changes anything.
- Every read runs in your own Chrome, signed in as you, through Microsoft's Playwright Extension. ThreadFox Lite never
  sees or stores your Reddit password.
- If no usable Node.js is installed, it downloads the official build from nodejs.org into `~/.threadfox/runtime`,
  checks it against the SHA-256 published in nodejs.org's SHASUMS256.txt (pinned in the source) and deletes a download
  that does not match, unrun. Nothing is installed system-wide and no administrator rights are used.
- It sends nothing to ThreadFox: no telemetry, analytics or accounts. The only hosts it contacts are reddit.com (in your
  Chrome), nodejs.org (only when Node.js is missing) and PyPI when your MCP client installs it.
- It keeps one lock file and a small state file in `~/.threadfox` so that ThreadFox apps on one computer read Reddit one
  call at a time and share Reddit's rate-limit cooldown.

## Supported versions

Only the latest release on PyPI (`threadfox-lite`) receives fixes.

## Reporting a vulnerability

Email support@threadfox.vip with "Security" in the subject, a description and, if you can, steps to reproduce. Please
do not open a public issue for a vulnerability. We acknowledge reports within two business days.
