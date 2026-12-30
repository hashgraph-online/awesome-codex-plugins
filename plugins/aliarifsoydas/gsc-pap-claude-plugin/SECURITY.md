# Security policy

## Reporting a vulnerability

Email **support@gscpap.com** with "Security" in the subject. Please do not open a public issue for a vulnerability. Say what you found, how to reproduce it and what it affects. We read every report and will tell you what we did about it.

In scope: the hosted MCP endpoint (`mcp.gscpap.com`), the API and sign-in (`api.gscpap.com`), the app (`app.gscpap.com`), and the files in this repository.

Please test only with your own account and your own sites, and do not run load or denial-of-service tests.

## What this repository contains

Manifests, documentation and skills written in Markdown. There is no executable code, no install script and no hook. The plugin adds one remote MCP server, `https://mcp.gscpap.com/mcp`.

## How access works

- Sign-in is OAuth 2.0 with PKCE. Google scopes are read-only: `webmasters.readonly`, plus `analytics.readonly` when you connect GA4. Bing uses Microsoft's read-only `webmaster.read`.
- Google and Bing refresh tokens are encrypted at rest with AES-256-GCM. Access tokens for this server are stored as SHA-256 hashes.
- You choose which sites an assistant may read at https://app.gscpap.com/account/sites, and can revoke access at https://app.gscpap.com/account/tokens or in your Google account.

## Supported versions

The hosted service always runs the latest version. For the plugin, use the latest release.
