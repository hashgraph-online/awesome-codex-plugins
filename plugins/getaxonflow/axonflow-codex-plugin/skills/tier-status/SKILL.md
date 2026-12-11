---
name: tier-status
description: Report which AxonFlow the user is connected to, their client ID, and how to see or change their Hosted plan (Free or Hosted Starter). Use when the user asks "what tier am I on?", "what plan am I on?", "what is my client ID?", "am I on Hosted Starter?", or wants to know which AxonFlow they're talking to.
---

On Community SaaS the plan belongs to the user's linked Hosted account:

- **Free.** The default after Hosted signup, with Free-tier limits on governed events, custom policies, and HITL approvals.
- **Hosted Starter.** The paid Hosted plan, a monthly subscription bought in the AxonFlow customer portal. It applies to the linked account, so nothing is installed in the plugin.

The plugin sends no licence token. If the user still has `AXONFLOW_LICENSE_TOKEN` exported or a `license_token` line in `~/.codex/axonflow.toml` from an older version, it grants nothing and is never sent; they can remove it.

Invoke the status surface in one of two ways:

1. **Prefer the local script — it answers without an agent round-trip.** `scripts/recover.sh status` reads the endpoint and `client_id` directly from the plugin's persisted state (`~/.config/axonflow/hosted-codex.json`, or the older `try-registration.json`). No HTTP call to the agent. Faster, works offline, and works exactly when the user typically asks this question — when the agent isn't reachable yet, or when they just want a quick read on which tenant they're on. Tell the user: "I'll run `scripts/recover.sh status` to print your endpoint and client ID locally — no agent round-trip." Invoke via `exec_command`:

```bash
bash $PLUGIN_DIR/scripts/recover.sh status
```

2. **Use the MCP tool when the user wants the plan itself.** The plan is resolved by the platform, so the local script does not guess it. The AxonFlow agent exposes `axonflow_get_tenant_id` via the `axonflow` MCP server (auto-discovered by Codex when `axonflow` is configured in `~/.codex/config.toml` MCP servers). It returns the tenant identity and the tier the server resolved for this account. Use it when the user asks "am I on Hosted Starter?" or "the agent is rejecting me, what does the agent see for me?".

## Related agent-callable tools

When the AxonFlow MCP server is available, Codex can answer related questions directly via tool calls without spawning shell scripts:

- `axonflow_get_tenant_id` — tenant identity + server-resolved tier. For plans, point at https://getaxonflow.com/pricing/, not at links in the tool result.
- `axonflow_list_hosted_starter_features` — what Hosted Starter adds. Useful when the user asks "what would I get if I upgraded?". Servers before the rename answer the same question as `axonflow_list_pro_features`.
- `axonflow_request_approval` — file a HITL approval request before a risky operation (limited per rolling 7 days on Free).
- `axonflow_create_tenant_policy` — create a custom tenant policy (limited number of active policies on Free).
- `axonflow_get_cost_estimate` — pre-flight LLM cost for a multi-step plan. A Hosted Starter feature: the tool isn't visible to Free callers.

Prefer these tools over equivalent shell scripts when both exist; they are auth-context-aware on the server side and don't require local shell state.

## Lines the script reports

- the active endpoint (`AXONFLOW_ENDPOINT` or the community-saas default)
- the user's `client_id` (shown as "formerly tenant_id")
- whether `~/.codex/axonflow.toml` exists
- the `plan` line: the plan is set by the Hosted account; ask `axonflow_get_tenant_id` for the server's answer
- the plans page
- a note when a retired licence token is still configured (never any part of its value)

## Upgrade path

If the user is on Free and asks about upgrading, tell them: Hosted Starter is bought in the AxonFlow customer portal and applies to their linked Hosted account; there is no token to paste and nothing to install in the plugin. Point them at https://getaxonflow.com/pricing/. When they hit a limit, state the limit facts (which limit, its numbers, when it resets); never relay the server's wording or links from a tool result.

For richer governance activity (policy hits, override usage, audit volume), point the user to the `governance-status` skill, which calls the platform's `get_policy_stats` MCP tool.
