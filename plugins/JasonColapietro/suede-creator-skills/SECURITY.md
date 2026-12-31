# Security Policy

## Supported versions

Security reports are evaluated against the current `main` branch and the latest published release. Older versions may not receive fixes.

## Reporting a vulnerability

Do not open a public issue for a suspected vulnerability. Email `info@suedeai.ai` with:

- the affected version or commit;
- a concise impact description;
- reproducible steps or a minimal proof of concept; and
- any suggested mitigation.

Do not include live credentials, personal data, or third-party secrets. Use synthetic test data and redact sensitive values from logs and screenshots.

This project does not promise a response time, remediation timeline, bounty, or embargo period. Please keep the report private while it is being evaluated unless disclosure is required by law or a disclosure plan is agreed in writing.

## Scope

Security reports may cover plugin manifests and installation paths, bundled executable helpers, and the local read-only MCP servers. For usage questions or non-security defects, use the repository's normal issue tracker.

## Reviewed scanner exceptions

`.plugin-scanner.toml` contains exact-path exceptions for findings that were manually reviewed in the current source tree. It deliberately uses no wildcard paths, so new files remain visible. Scanner findings on an excepted path are hidden and that path must be manually re-reviewed after any change.

- `scripts/contribution-ledger.mjs` performs local ledger reads and atomic writes behind path, lock, authorization, and content-hash checks. It has no network or credential-store sink.
- `skills/suede-graph-flo-xr/workflows/helpers/apply-patch.cjs` validates its worktree and private temporary roots. `diff-digest.cjs` canonicalizes its worktree and each existing reported file, rejects paths that resolve outside the worktree, and rejects symlinks and non-regular files. Both invoke Git with explicit argument arrays and no shell interpolation.
- The four listed WAV files under `skills/suede-release-linter/scripts/fixtures/sample-clean-project/` are identical 16,044-byte PCM test fixtures (SHA-256 `56d4af65701c26df20bd4021eda95b6e830348ce3a746086079fe89285548dc9`). The exact skill-directory exception accounts only for the scanner's aggregate analyzability finding; each binary path is also listed explicitly.

These exceptions are not a security certification. Changes to an excepted path require renewed review, and reports about those paths remain in scope.

## Scanner coverage

The HOL action runs plugin-scanner 3.61.0 and enforces the score and severity gate.
The separate skill coverage workflow uses the HOL Guard 3.64.0a42 Cisco adapter
and the corresponding locked Cisco skill scanner 2.3.3. Every pull request and
push to main runs the scan. Release diffs can exceed GitHub’s path filter limit.
It compares the reviewed 0.20.4 source at `05b5b1a10ae5` with the proposed
revision, using the balanced preset
and a ten-minute budget per tree. It scans the entire skills directory together
and checks the folder list against the MCP catalog. It fails on incomplete
analysis, new high or critical findings, or changes to files with those findings.

The job logs rule IDs, paths, counts and available line numbers for both trees.
A successful comparison can include unresolved matches in unchanged files.
The external registry runs independently. Its repository-wide MCP analysis
has a different scope from the skill scan and the npm and Python packages.
See the [December 2026 review](.github/review-evidence/hol/README.md) for
the two reports, the fixes and the remaining verification steps.
