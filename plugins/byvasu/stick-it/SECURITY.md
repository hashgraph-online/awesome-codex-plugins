# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `2.x` | Yes |
| `< 2.0` | No (upgrade to `2.1.x`) |

## Reporting a Vulnerability

Please report security issues privately through **GitHub Security Advisories** on this repository (`https://github.com/byvasu/stick-it/security/advisories/new`).

Do not open public issues for suspected vulnerabilities. We aim to acknowledge reports within 72 hours and ship fixes promptly on `main`.

## Security Notes

- **Local-first & offline rendering:** `stick-it` renders 2D Canvas and Three.js/Rapier3D scenes locally via headless Chromium (`127.0.0.1` ephemeral static server) and bundled FFmpeg (`imageio-ffmpeg`). It requires no API keys, collects no telemetry, and sends no user data to external servers.
- **No hardcoded credentials:** Static scanners may flag high-entropy substrings in `packages/engine-3d/vendor/rapier.mjs:1`. That file is the unmodified official `@dimforge/rapier3d-compat` (`0.21.0`) ES module bundle, which embeds its compiled Rust WebAssembly binary (`AGFzbQE...`) as base64 inline for offline execution.
- **Optional external asset imports:** `scripts/import_svg_asset.py` only fetches explicit URLs you pass and logs license/source attribution to `credits.json`.
