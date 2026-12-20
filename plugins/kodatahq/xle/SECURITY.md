# Security policy

## Reporting a vulnerability

Please report security issues privately, through GitHub's private vulnerability reporting:
open the repository's **Security** tab and choose **Report a vulnerability**
(https://github.com/kodatahq/xle/security/advisories/new). Do not open a public issue.

Include what you found, how to reproduce it (a workbook or command if relevant), and the
version (`xle --version` or the plugin version). We will acknowledge the report, keep you
informed while we fix it, and credit you in the advisory if you wish.

## Scope

xle reads and writes untrusted `.xlsx`/`.xlsm` files, so the most relevant issues are:
crashes, hangs or memory exhaustion on a crafted workbook, path traversal or writes outside
the requested output path, code execution, and the plugin launcher accepting an engine
archive whose checksum does not match `release.json`.

## Supported versions

Only the latest commit on `main` and the current `plugin` branch receive fixes.
