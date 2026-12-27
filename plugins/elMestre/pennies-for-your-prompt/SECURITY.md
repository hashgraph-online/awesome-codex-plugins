# Security

Please report a security problem privately, through GitHub's [private vulnerability reporting](https://github.com/elMestre/pennies-for-your-prompt/security/advisories/new), not in a public issue.

What pennies touches, so you can judge a report against it: it reads the transcripts Codex, Claude Code and Antigravity keep on your machine, writes its copy of the price list, and its one network request downloads `prices.json` from this repository. It runs no code it downloads, sends nothing from your sessions, and has no dependencies.
