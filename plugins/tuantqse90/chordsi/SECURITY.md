# Security policy

## Reporting a vulnerability

Please report security issues privately through GitHub's "Report a vulnerability" (Security tab of this repository), or open an
issue with only a request for a private contact if that is not available. Do not post exploit details in public issues.

We aim to acknowledge reports within 3 days and to ship a fix or mitigation for confirmed issues as fast as their severity requires.

## Scope

- This repository: the skills under `skills/` (SKILL.md and their Python scripts) and the plugin, extension and registry manifests.
- The hosted services they call: `https://chordsi.xyz/mcp` (the ChordSI MCP server) and `https://api.getchord.xyz/v1` (Chord's API).

## Design notes

- No secrets in the repository. A skill reads an optional `CHORD_API_KEY` from the environment and sends it only to
  api.getchord.xyz; it never prints it.
- Non-custodial: no skill signs, and none asks for, receives or stores a private key or seed phrase. Trade skills return unsigned
  transactions; signing happens in the person's own wallet after an explicit yes.
- Scripts use the Python standard library only and talk to api.getchord.xyz over HTTPS; nothing else is fetched or run.
