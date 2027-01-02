# Endpoint and approval contract

Use this reference when the selected Xquik route or approval boundary is
unclear. The rules apply to CLI, Desktop, dashboard, gateway, scheduled, and
delegated Hermes Agent sessions.

## Tool matrix

| Tool | API key | Network | Action gate | User approval |
|---|---:|---:|---:|---:|
| `tweet_explore` | No | No | No | No |
| `tweet_read` | Yes | Yes | No | No for public read-only routes |
| `tweet_action` | Yes | Yes | Yes | Yes for the exact operation |

`tweet_explore` reads the bundled catalog. `tweet_read` accepts only
catalog-listed read-only routes. `tweet_action` handles writes, private reads,
monitors, webhooks, extraction jobs, giveaway draws, and media operations.

## Approval checklist

Before you call `tweet_action`, state and confirm these items.

1. The catalog-listed endpoint and method.
2. The target account or workflow.
3. The complete payload without credentials.
4. The expected side effects and reason.
5. The user's explicit approval for this operation.

Approval for one operation does not authorize retries, related operations, or
future scheduled runs. Stop after policy, authentication, validation, or
account-state failures. Non-GET calls through `tweet_action` send an
`Idempotency-Key` header automatically and reuse it on transient retries. Pass
`idempotency_key` to supply your own key.

## Runtime interfaces

Hermes Tweet uses 1 plugin entry point across Desktop, TUI, CLI, dashboard, and
gateway. Install and configure the plugin on the Hermes runtime host where tools
execute. Remote Desktop profiles do not move secrets or plugin state from the
gateway host.

Use active CLI or gateway sessions for `/xstatus` and `/xtrends`. Keep
`HERMES_TWEET_ENABLE_ACTIONS=false` unless the session intentionally permits an
approved account-changing operation.

## Runtime checks

```bash
hermes plugins list
hermes tools list
```

Confirm `tweet_explore` works without `XQUIK_API_KEY`, and `tweet_read` appears
with the key. Confirm `tweet_action` stays hidden unless
`HERMES_TWEET_ENABLE_ACTIONS=true` is set.

After environment changes, reload an active CLI session. For gateway use, run
`hermes gateway restart`, then start a new session.

## Version history

- **0.1.8.** Clarify the separate Xquik MCP integration and package discovery scope.
- **0.1.7.** Align prepaid read and direct MPP metadata with the current API.
- **Unreleased.** Add marketplace metadata, required sections, and reference docs.
- **Unreleased.** Add capability declarations, risk controls, and release gates.
- **0.1.6.** Refresh catalog wording from the current Xquik OpenAPI.
- **0.1.5.** Add registry metadata and Hermes runtime guidance.
- **0.1.4.** Add public registry frontmatter for Skill discovery.
