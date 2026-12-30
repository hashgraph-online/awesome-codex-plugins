# Security policy

## Supported versions

Only the latest release and the `main` branch receive fixes.

## Reporting a vulnerability

Please do not post exploit details in a public issue. Open an issue titled
"Security contact" without details, and a maintainer will reply with a private channel.

We aim to acknowledge reports within 7 days.

## Scope

banner-loop runs local shell scripts, Blender and FFmpeg on files in your own project.
It has no network service, no MCP server and stores no credentials. `bin/fetch-assets.mjs`
downloads CC0 textures only from the URLs listed in `assets/manifest.json`.
