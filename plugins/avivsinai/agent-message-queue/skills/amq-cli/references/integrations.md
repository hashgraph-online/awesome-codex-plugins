# Orchestrator Integrations

External orchestrators emit ordinary AMQ messages directly with `amq send`
(using `AMQ_GLOBAL_ROOT` or `~/.amqrc` for root resolution, and
`amq doctor --ops` for diagnostics).

AMQ's core transport is the **message**. Orchestrators translate their own
lifecycle or task events into ordinary AMQ messages themselves; AMQ ships no
first-party orchestrator adapter.

## Root Resolution

For orchestrator-spawned agents, make the queue discoverable even when the
process starts outside an AMQ-enabled repo. Global settings are fallbacks and
do not shadow a project-local config:

```bash
export AMQ_GLOBAL_ROOT="$HOME/.agent-mail"
```

Or create `~/.amqrc` with `{"root": ".agent-mail"}`. Root precedence and the
Git worktree rules are in [Environment Rules](operations.md#environment-rules).

## Runtime Diagnostics

Use `amq doctor --ops`; see [Diagnostics](operations.md#diagnostics).

## Message Shape

Integration messages are self-delivered and carry metadata under `context.orchestrator`:

```json
{
  "orchestrator": {
    "version": 1,
    "name": "kanban",
    "transport": "bridge",
    "event": "task_ready_for_review",
    "workspace": {
      "id": "workspace-123",
      "path": "/abs/path/to/worktree"
    },
    "task": {
      "id": "task-42",
      "prompt": "Review PR #47",
      "column": "review",
      "state": "awaiting_review",
      "review_reason": "task_ready_for_review",
      "agent_id": "codex"
    }
  }
}
```

Common labels:

- `orchestrator`
- `task-state:<state>`
- `handoff`
- `blocking`

For the formal envelope and stability notes, see [the adapter contract](https://github.com/avivsinai/agent-message-queue/blob/main/docs/adapter-contract.md).
