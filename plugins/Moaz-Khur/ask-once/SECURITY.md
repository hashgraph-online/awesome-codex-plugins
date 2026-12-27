# Security policy

Ask Once is plain text: instruction files, plugin manifests and documentation. The only script is `install.sh`, an
optional installer that copies or downloads these files into your rule files (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`,
Cursor rules). It has a `--dry-run` mode that writes nothing. There are no hooks and no MCP servers, and the
instruction files make no network calls.

## Reporting a problem

If you find something in this repository that could cause harm, for example an instruction that could lead an AI
agent to leak data, run something unsafe or skip a safety check, or a bug in `install.sh` that overwrites files:

1. Report it privately through GitHub: **Security** tab > **Report a vulnerability**.
2. Please don't open a public issue for it until it's fixed.

You'll get a reply within 7 days. Fixes are released on the `main` branch, which is the only supported version.
