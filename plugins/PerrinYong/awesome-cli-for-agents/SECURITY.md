# Security Policy

## Scope of This Repository

`awesome-cli-for-agents` is a static, curated data catalog (`data/catalog.json`), documentation build pipeline (`scripts/build.py` using Python standard library only), and read-only routing skill (`SKILL.md`).

- **Zero runtime code execution on user machines**: Installing `SKILL.md` provides plain-Markdown tool selection guidance only; it does not install background daemons, telemetry hooks, or binary executables.
- **Zero prompt-injection policy**: `scripts/build.py --check` enforces automated checks ensuring `SKILL.md` and catalog descriptions never contain instruction-override phrases or unsolicited repository mutation commands.
- **GitHub Actions hardening**: All workflows pin third-party actions to immutable 40-character commit SHAs, declare minimal `permissions`, and pass untrusted Issue/PR fields exclusively via environment variables rather than shell interpolation.

## Reporting a Security Concern or Malicious Listed Tool

If you discover:
1. A security issue in this repository's GitHub Actions workflows or static web directory (`docs/index.html`); or
2. Evidence that a third-party CLI listed in `data/catalog.json` has been compromised, abandoned with a hijacked domain, or contains credential-exfiltration / prompt-injection behavior:

Please report it via:
- **[GitHub Private Vulnerability Reporting](https://github.com/PerrinYong/awesome-cli-for-agents/security/advisories/new)** (preferred for workflow or supply-chain issues), or
- Opening an urgent removal Issue / Pull Request on `data/catalog.json` if a listed upstream package is publicly known to be compromised.

Compromised or malicious upstream entries are removed immediately upon verification.
