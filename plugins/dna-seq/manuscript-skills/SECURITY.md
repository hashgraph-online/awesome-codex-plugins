# Security policy

## Reporting a vulnerability

Report a vulnerability privately through GitHub: open the repository's **Security** tab and choose
**Report a vulnerability** (https://github.com/dna-seq/manuscript-skills/security/advisories/new). Please do not
open a public issue for it.

Say what you found, how to reproduce it, and which release you used (the `version` in
`.claude-plugin/plugin.json`). We answer within seven days, and fix a confirmed vulnerability in the next release,
naming you in its notes unless you ask us not to.

## Supported versions

Only the latest release on `main` gets fixes. Update the plugin before reporting.

## What the plugin touches

The skills read the manuscript and the project folder you point them at, write their results in a run folder
beside it, and reach the network only for public scholarly services (Crossref, PubMed, Europe PMC, NCBI, DataCite,
journal pages) and, when you set them up, Google Drive or Google Docs. They hold no credentials of their own.
