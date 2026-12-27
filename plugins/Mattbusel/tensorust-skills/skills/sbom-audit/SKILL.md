---
name: sbom-audit
description: Audit a software bill of materials (SBOM, CycloneDX or SPDX JSON) against the build it claims to describe, and generate SBOMs from the real build. Finds crates and C/C++ libraries the build links but the SBOM omits (OpenSSL, curl, SQLite, zlib, zstd, AWS-LC built in through -sys and -src crates), phantom components the build never compiles, version and hash drift from Cargo.lock, yanked crates, unpinned and unhashed components and missing licenses; signs release attestations in a hash-chained ledger. Use for SBOM review, supply chain security, EO 14028, EU Cyber Resilience Act, FDA premarket SBOMs, release CI gates and vendor SBOM checks.
---

# SBOM audit

Uses `sbom-attest`, an open-source Rust CLI and GitHub Action (crates.io `sbom-attest`), and the hosted SBOM Attest Pro API at `https://sbom.tensorust.com` for signed release attestations.

## When to use

- The user has an SBOM (`*.cdx.json`, `*.spdx.json`, `bom.json`) and asks whether it is complete or correct.
- A Rust or mixed Rust and C/C++ project needs an SBOM made from the build rather than from manifests.
- CI should fail when a release SBOM disagrees with what was built.
- A release needs a signed, verifiable record of what it contained.

## Audit an SBOM

```sh
cargo install sbom-attest
# in the workspace the release was built from:
sbom-attest audit dist/app.cdx.json --package my-app --target x86_64-unknown-linux-gnu \
  --features tls,metrics --json audit.json --summary audit.md
# from a released binary built with cargo-auditable (no Cargo.toml needed):
sbom-attest audit sbom.cdx.json --binary target/release/my-app
```

Exit codes: 0 pass, 1 findings, 2 error. Checks: `omitted`, `omitted-build`, `vendored-c`, `version-drift`, `hash-drift`, `phantom`, `unpinned`, `unhashed`, `yanked`, `no-license`. A check that cannot run fails rather than passing silently. `--waive <check>` turns one off and records the waiver in the report.

## Generate an SBOM from the build

```sh
sbom-attest generate --locked --package my-app --target x86_64-unknown-linux-gnu --cdx my-app.cdx.json
sbom-attest generate --locked --target all --spdx my-app.spdx.json
```

Then audit the result the same way.

## CI gate (GitHub Actions)

```yaml
- run: cargo cyclonedx --format json      # or syft, cargo-sbom, sbom-attest generate
- uses: Mattbusel/sbom-attest@v0.5.1
  with:
    sbom: my-app.cdx.json
    package: my-app
```

The report goes to the job summary and the job fails on any finding.

## Signed release attestations (SBOM Attest Pro)

`POST https://sbom.tensorust.com/api/sbom/attest?project=<name>&release=<tag>` with the CycloneDX or SPDX JSON as the body and `Authorization: Bearer sap_live_...` returns findings, drift from the previous release, the policy result and a signed ledger receipt. Releases are immutable. Anyone can verify a receipt without a key: `POST https://sbom.tensorust.com/api/sbom/verify`. OpenAPI: `https://sbom.tensorust.com/openapi.json`. Plans: https://sbom.tensorust.com/#pricing

## Steps

1. Find the SBOM and the build it describes (release tag, package, target triple, features). Check out that tag before auditing.
2. Run `sbom-attest audit`. Group findings by check; lead with `vendored-c` and `omitted` (vulnerabilities in those components would never match the product), then `phantom` (noise that hides real exposure), then drift and yanked versions.
3. If the SBOM came from a manifest-based tool, replace its generator step with `sbom-attest generate --locked` for the same target and features, and audit again.
4. Report the counts per check, the named libraries and versions, and the command that fixes it.
