# Security

## Reporting a vulnerability

Report a security problem in this repository, or in the hosted Rank By AI MCP server at
`https://rankbyai.live/api/mcp`, through the contact form at https://rankbyai.live/contact. Put "Security" in the
subject and leave out exploit details you would not want stored in a form; we reply with a way to send them.

Please do not open a public issue for a vulnerability.

## Scope

- The skills in `skills/` and the plugin in `plugins/rankbyai/`. Neither holds a secret; `tests/rules.test.mjs`
  checks that.
- The MCP server they connect to. It uses OAuth 2.1 (PKCE S256, dynamic client registration) or an API key the user
  makes in their own dashboard. Never put a key in this repository or in an issue.

## Supported versions

The latest commit on `main` and the latest tagged release.
