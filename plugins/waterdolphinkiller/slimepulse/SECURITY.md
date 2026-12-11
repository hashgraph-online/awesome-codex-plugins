# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :--- |
| 6.x | Yes |
| < 6.0 | No |

## Local-First & Privacy Architecture

SlimePulse runs 100% locally with zero telemetry, no cloud accounts, and no outbound data uploads:
- **Keyboard animation privacy**: Global keystroke ripples immediately discard keycodes and never store, log, or transmit keystrokes.
- **Desensitized evidence ledger**: Verification records in `~/.slimepulse` use HMAC-SHA256 digests (`object_hmac.key`) with zero plaintext code or file paths.
- **Local secret scrubbing**: Stack traces dropped onto the slime are scrubbed locally across 12 secret classes before entering your clipboard.
- **Localhost bind**: The local event/usage listener (`127.0.0.1:47890`) binds exclusively to loopback.

## Reporting a Vulnerability

Please report security issues privately rather than opening a public issue:
1. Open a private vulnerability report via [GitHub Security Advisories](https://github.com/waterdolphinkiller/slimepulse/security/advisories/new).
2. Include reproduction steps, affected version/platform, and potential impact.

We aim to acknowledge reports within 72 hours and ship fixes promptly for supported `6.x` releases.
