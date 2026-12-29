# Security Policy

## Scope

`dealportrait/skills` contains pure Markdown `SKILL.md` instructions, reference playbooks, and static plugin manifests (`plugin.json`, `.claude-plugin/marketplace.json`, `.cursor-plugin/plugin.json`).

- No runtime executables, compiled binaries, or obfuscated scripts are distributed in this repository.
- No telemetry or remote prompt fetching is performed by any skill file.
- Standalone mode runs entirely inside the user's local agent workspace without external network credentials.
- Optional live publishing uses the official hosted DealPortrait MCP server (`https://mcp.dealportrait.com/mcp`) or the open MIT DealPortrait CLI (`npm install -g dealportrait`) over HTTPS with OAuth 2.1 + PKCE (`S256`) or explicitly user-supplied scoped Bearer keys.

## Pre-Transfer Consent & Data Minimization

All skills (`v1.0.1+`, including `proposal-autopilot` and `abm-proposal-campaign`) enforce an explicit consent and data-minimization gate before invoking DealPortrait MCP or CLI write operations (`upsert_prospect`, `add_prospect_note`, `add_stakeholders`, `upload_document`, `create_deck`, `clone_deck`, `batch_render_blueprint`, `edit_deck`, and CLI equivalents):

- Active MCP or CLI connectivity alone does not authorize uploading confidential workspace materials, raw discovery transcripts, internal staffing/margin numbers, security vulnerabilities, or unnecessary personal PII.
- Every skill clarifies that `auto_publish: false` disables public link access, not external transmission and storage inside the connected DealPortrait workspace.
- Optional CRM persistence helpers (`add_prospect_note`, `add_stakeholders`) are strictly opt-in upon explicit user instruction.
- `proposal-autopilot` requires explicit human approval before publishing any live buyer URL or sending any drafted follow-up email.
- `abm-proposal-campaign` enforces three human gates (shortlist approval, Master Blueprint sign-off, and Contact Sheet publish sign-off) and explicitly forbids bypassing CAPTCHAs, WAFs, or login walls.

## Reporting a Vulnerability

Please report security issues or suspicious skill behavior privately to **hello@dealportrait.com**. We acknowledge reports within one business day.
