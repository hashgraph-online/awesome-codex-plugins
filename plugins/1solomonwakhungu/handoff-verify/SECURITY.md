# Security Policy

## Scope and Trust Model

`handoff-verify` is a local, deterministic Python CLI with zero third-party runtime dependencies. The verifier makes no network calls and treats transcripts and claim text as untrusted data. It reads only the transcript and the repository files that the caller or hook payload points to. The only command that writes is `handoff-verify init --write`, which merges hook entries into the settings file you name. When Python runs the package or plugin, it may also write standard bytecode cache files (`__pycache__`) inside the package or plugin folder; those files contain no session content.

## Supported Versions

Security fixes go into the latest release on PyPI. Older releases are not patched.

## Reporting a Vulnerability

Please report security issues privately through GitHub Security Advisories on this repository:

https://github.com/1solomonwakhungu/handoff-verify/security/advisories/new

Include reproduction steps, a minimal sample transcript or input if relevant, and the `handoff-verify --version` output. Please avoid opening public issues for undisclosed vulnerabilities.
