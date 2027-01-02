# quorumproof-verify

[![Quorum-Proof/quorumproof-verify MCP server](https://glama.ai/mcp/servers/Quorum-Proof/quorumproof-verify/badges/score.svg)](https://glama.ai/mcp/servers/Quorum-Proof/quorumproof-verify)

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/quorumproof-com-docs-390865ea/badge.svg)](https://www.tensorblock.co/mcp/servers/quorumproof-com-docs-390865ea)

[![Listed in ToolIndex](https://toolindex.org/badges/toolindex.svg)](https://toolindex.org/)

Offline, local CLI tools with zero network calls and zero account requirements:

1. **`.NET` (`MidpointRounding.ToEven`) vs SQL Server (`ROUND()`) batch tie-out** for CSV, TSV, JSON, or stdin.
2. **Release artifact `MANIFEST.sha256` generator and offline verifier** for arbitrary folders, using reads that never follow a link (`dir_fd` + `O_NOFOLLOW`, or the Windows equivalent).
3. **QuorumProof evidence bundle verifier** checking `MANIFEST.sha256` file digests, hash-chain continuity, summary parity, and optional Ed25519 signature envelopes.

Core rounding and SHA-256 manifest commands use the Python 3.10+ standard library only (zero required runtime dependencies). Optional Ed25519 manifest signing (`--sign-key`) and verification (`--pubkey`) use the `cryptography` extra.

## Installation

Install from GitHub:

```bash
# Core CLI (stdlib-only Python >= 3.10: rounding tie-out + SHA-256 manifest + unsigned bundle verification)
pip install "git+https://github.com/Quorum-Proof/quorumproof-verify.git"

# Optional Ed25519 signing and signature verification support
pip install "quorumproof-verify[cryptography] @ git+https://github.com/Quorum-Proof/quorumproof-verify.git"
```

On Windows, with Python from [python.org](https://www.python.org/downloads/windows/) and without Git, run this in PowerShell:

```powershell
py -m pip install "quorumproof-verify[cryptography] @ https://github.com/Quorum-Proof/quorumproof-verify/archive/refs/heads/main.zip"
py -m quorumproof_verify.cli bundle .\evidence_bundle --pubkey .\quorumproof-bundle-signing-key.pem --strict
```

## 1. `.NET` vs SQL Server Rounding Batch Tie-Out

`.NET` defaults to banker's rounding (`MidpointRounding.ToEven`, `63.825 -> 63.82`), whereas SQL Server `ROUND(..., 2)` rounds midpoints away from zero (`63.825 -> 63.83`). Use exact decimal arithmetic (never IEEE-754 floats) to audit invoice, payroll, or tax batches in CI:

```bash
# Single pair check (exits 1 when drift != 0.00)
quorumproof-verify rounding --amount 1110.00 --rate 0.0575 --json

# Batch CSV with custom column names, percentage tax rates, and row IDs
quorumproof-verify rounding \
  --csv invoices.csv \
  --id-col invoice_id \
  --amount-col subtotal \
  --rate-col tax_pct \
  --rate-unit percent \
  --only-drift \
  --json

# Read TSV or JSON from stdin
cat batch.tsv | quorumproof-verify rounding --input - --format tsv --json

# Report drift without failing the pipeline step
quorumproof-verify rounding --json-input orders.json --id-col order_id --no-fail-on-drift --json
```

Batch `--json` output includes `rows_checked`, `matching_count`, `drift_count`, `total_exact`, `total_dotnet`, `total_sql_server`, `total_drift` (signed net drift), `abs_total_drift` (sum of `abs(drift)` so offsetting `+0.01` / `-0.01` rows are never hidden), `rows`, and `drift_rows`.

## 2. Offline Release Folder `MANIFEST.sha256` Create & Verify

Hash every regular file in any build or release directory and verify it offline in CI or customer environments:

```bash
# Generate MANIFEST.sha256 in ./dist-release (stdlib-only)
quorumproof-verify manifest create ./dist-release --exclude "*.tmp" --json

# Verify offline and fail if unmanifested files were added
quorumproof-verify manifest verify ./dist-release --exclude "*.tmp" --strict --json
```

`manifest create` leaves out `.git`, `.hg`, `.svn`, `__pycache__`, `.pytest_cache` and `.DS_Store` in the root and says so. With `--strict` or `--fail-on-extra`, `manifest verify` refuses every file that the manifest does not list, there too. Allow such a folder on purpose with `--exclude .git`.

With the optional `[cryptography]` extra installed, you can sign `MANIFEST.sha256` into `MANIFEST.sig.json` with an unencrypted Ed25519 private key PEM and verify with the trusted public key:

```bash
quorumproof-verify manifest create ./dist-release --sign-key release-ed25519.pem --json
quorumproof-verify manifest verify ./dist-release --pubkey release-ed25519.pub.pem --strict --json
```

## 3. QuorumProof Evidence Bundle Verification

```bash
# Offline SHA-256 and hash-chain verification (reports INTEGRITY_OK_UNSIGNED when unsigned)
quorumproof-verify bundle ./evidence-dir --json

# Signed integrity verification (exits 0 when crypto/chain integrity holds). The JSON verdict PASS_READY_FOR_RELEASE is about the evidence.
# It does not allow a release: release_authorized stays false until --release-policy can verify the tripwire anchor.
quorumproof-verify bundle ./evidence-dir --pubkey trusted-ed25519.pub.pem --strict --json

# Dual classical + Category-5 FIPS-205 SLH-DSA witness verification (no OpenSSL needed: the check is part of this package)
quorumproof-verify bundle ./evidence-dir \
  --pubkey trusted-ed25519.pub.pem \
  --slh-dsa-pubkey trusted-slh-dsa.pub.pem \
  --require-slh-dsa \
  --strict --json

# Release policy gate (fails closed with exit 3 until tripwire anchor verification is supported)
quorumproof-verify bundle ./evidence-dir --pubkey trusted-ed25519.pub.pem --release-policy --strict --json
```

## 4. Offline Local MCP Stdio Server

Run a local, zero-egress Model Context Protocol (MCP) server over stdio with zero third-party dependencies:

```bash
quorumproof-verify mcp
# or via Docker:
docker build -t quorumproof-verify-mcp .
docker run -i --rm quorumproof-verify-mcp
```

Exposed offline tools:
- `compare_rounding`: Exact decimal comparison of `.NET` (`MidpointRounding.ToEven`) vs SQL Server (`ROUND()`) for single pairs or batches.
- `verify_manifest_directory`: Link-safe offline `MANIFEST.sha256` verification on Linux, macOS and Windows.
- `reconcile_multiset_rows`: Exact multiset (`GROUP BY` / `EXCEPT ALL`) comparison detecting swapped duplicate rows.

### Connecting from Codex CLI & Claude Code

This repository also ships `.codex-plugin/plugin.json`, `.claude-plugin/plugin.json`, and `.mcp.json`.

Connect the local zero-egress stdio server:

```bash
# Codex CLI (local offline stdio)
codex mcp add quorumproof-local -- quorumproof-verify mcp

# Claude Code (local offline stdio)
claude mcp add quorumproof-local -- quorumproof-verify mcp
```

Or connect the free, no-signup read-only public Streamable HTTP endpoint (`com.quorumproof/quorumproof-mcp`):

```bash
# Codex CLI (public Streamable HTTP)
codex mcp add quorumproof --url https://quorumproof.com/mcp

# Claude Code (public Streamable HTTP)
claude mcp add --transport http quorumproof https://quorumproof.com/mcp
```

### Glama MCP Server Listing

View [Quorum-Proof/quorumproof-verify on Glama](https://glama.ai/mcp/servers/Quorum-Proof/quorumproof-verify) to:

- browse the server's tools and check its quality score
- inspect the [hosted Streamable HTTP connector](https://glama.ai/mcp/connectors/com.quorumproof/quorumproof-mcp)
- test the server online using [MCP Inspector](https://glama.ai/mcp/inspector)

[![Quorum-Proof/quorumproof-verify MCP server](https://glama.ai/mcp/servers/Quorum-Proof/quorumproof-verify/badges/score.svg)](https://glama.ai/mcp/servers/Quorum-Proof/quorumproof-verify)

## Rehearse a restore offline

The `reconcile_multiset_rows` tool compares two extracts. When you supply a nonempty `keys` list, every row must contain every selected field. A missing field returns `ARGUMENTS_INVALID`. An explicit JSON `null` remains a value.

Run the [SQLite example](examples/restore_projection.py) from a source checkout with Python 3.10 or later.

```sh
PYTHONPATH=src python examples/restore_projection.py
```

The example backs up two synthetic invoices into a second in-memory database. Reversing the row order passes. Dropping the nullable fee column from the export returns `ARGUMENTS_INVALID` even though the row counts agree. Replacing a null fee with zero reports `drift`. Rolling back that change restores parity. The command exits nonzero if any result differs.

This checks the supplied rows. Empty extracts cannot establish which columns exist in the database.

## Exit Codes

- `0`: Verification passed, or rounding input has zero drift (or `--no-fail-on-drift` was set).
- `1`: Rounding drift detected (`rounding`), hash/digest/signature mismatch, chain tamper, or unmanifested extra file (`--fail-on-extra`).
- `3`: Invalid CLI arguments, malformed UTF-8/JSON/CSV input, missing files, symlinks/unsafe paths, missing `[cryptography]` extra when `--sign-key`/`--pubkey` is passed, or any failure under `--strict`.

## Requirements & Platform Notes

- Python `>= 3.10`.
- Directory verification (`bundle` and `manifest`) works on Linux, macOS, BSD and Windows. It opens every folder and file relative to its open parent and never follows a link. A platform that cannot do that gets `BUNDLE_PLATFORM_UNSUPPORTED`. `rounding` works on any Python 3.10+ platform.
- On Windows the check also refuses junctions and mounted folders, names that differ from the disk in upper or lower case, 8.3 short names, alternate data streams (`file:stream`), device names such as `NUL`, and names that end in a dot or a space. Paths longer than 260 characters work without a system setting. Extra streams on a listed file, such as the mark Windows puts on downloads, are not part of its digest.

## License

MIT. See [LICENSE](LICENSE).
