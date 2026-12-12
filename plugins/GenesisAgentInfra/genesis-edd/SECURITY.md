# Security

Please do not report a vulnerability in a public issue. Report it privately: open the
repository's Security tab and choose "Report a vulnerability", or go to
https://github.com/GenesisAgentInfra/genesis-edd/security/advisories/new.

Say what an attacker controls, what happens, and how to reproduce it. A synthetic
example repository is the most useful proof.

## In scope

- The `genesis-edd` CLI (`bin/genesis-edd.js` and `src/`).
- The plugin manifests (`.claude-plugin/`, `.codex-plugin/`), bundled skills (`skills/`),
  their `scripts/run.mjs` launchers, and `genesis-edd init`.
- Host environment variable withholding and build-identity handling when `eval check`,
  `run start`, and `loop` invoke Docker and Harbor.

For example: a repository, spec, or eval artifact whose content makes the CLI execute
unintended code on the host, write outside the project's `.genesis/` or `openspec/`
directories (or the target skill directory during `init`), or pass withheld host
environment variables into a Docker or Harbor run.

## Supported versions

Fixes land on `main` and ship in the latest version listed in
[CHANGELOG.md](CHANGELOG.md). To update an installation, see
[guide/setup.md#update](guide/setup.md#update).
