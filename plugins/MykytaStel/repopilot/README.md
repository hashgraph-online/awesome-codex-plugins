# RepoPilot plugin

Creates a worktree-scoped session record when a coding-agent session starts,
resumes it without moving its boundary, and reviews the session before it
finishes. If the agent
skipped, focused, removed, or weakened a test (including `exit(0)` short-circuits
or weakened shared test helpers), broke a surviving local caller (removed JS/TS
export or Rust public function/arity/field/enum variant), added a lint, type,
coverage, or RepoPilot suppression, relaxed a CI gate, removed an auth check,
or let request input reach SQL, a shell, or a filesystem path sink, the stop is
blocked and the agent gets the list with file and line. It must restore each
check, update broken callers, or explain why the change is intended. Each
signal is raised once per session. Other sensitive changes, such as a
dependency bump or an edited workflow, stay in the review report and do not
stop the agent.

The CLI keeps an atomic record under `.repopilot/sessions/`, a compatibility
marker at `.repopilot/snapshot.json`, and review results under
`.repopilot/results/`. These files are excluded through the worktree's
`.git/info/exclude`.

The same directory installs in Claude Code and Codex. It registers the local
RepoPilot MCP server and four independently invoked skills: `prepare-change`,
`review-session`, `verify-change`, and `handoff-change`.

## Requirements

The `repopilot` CLI on `PATH`:
`npm install -g repopilot` or `cargo install repopilot`. Outside a Git
repository the hooks do nothing. Inside Git, a missing/old CLI or a failed
snapshot/review emits a diagnostic instead of silently implying a clean review.
Check `command -v repopilot` and `repopilot snapshot --help` in the terminal
launching your agent. Session hooks need `--transition` and
`review --session-id`; integrity review signals need version 0.24 or newer.
The current stable release is 0.29.0 and predates session transitions, so use
a build that exposes those options.

The scripts require a POSIX `sh`, Git, and standard shell utilities. They are
tested on Unix; native Windows CLI/MCP smoke tests do not verify shell hooks.
The `.repopilot` state directory must be writable. Session records and Git
baseline refs are scoped by worktree and session ID. Multiple sessions can use
one worktree, but Git cannot identify which session authored each later edit;
the shared-scope flag records this limitation.

## Install

Claude Code:

```text
/plugin marketplace add MykytaStel/repopilot
/plugin install repopilot@repopilot
```

Codex, then trust the two hooks once in `/hooks`:

```bash
codex plugin marketplace add MykytaStel/repopilot
codex plugin add repopilot@repopilot
```

## What runs

| Hook | Script | What it does |
|---|---|---|
| `SessionStart` | `scripts/snapshot.sh` | Start or resume the client/session record |
| `Stop` | `scripts/guard.sh` | Review by session ID; retain the completed JSON result; request one continuation when policy blocks |

Claude Code and Codex use the same review and gate decision, with a small
client-specific response adapter. The stop response says whether review and the
configured gate ran, and distinguishes a missing baseline, busy review,
timeout, stale session, and tool failure. After feedback, a changed workspace
gets a fresh review; a completed result is reused at the same workspace
revision. An already-active stop acknowledges the existing feedback without
starting another prompt cycle. If
Codex refuses hook trust before launch, no baseline, review, or gate ran; review
manually with `repopilot review --since-snapshot --session-id <id>`.

Everything runs locally. RepoPilot sends no source code anywhere and calls
no language model. The agent receives hook feedback and MCP results under its
own data-handling settings. To read the full report yourself, run
`repopilot review --since-snapshot --session-id <id> --detail full`, using the
session ID printed by `repopilot snapshot`.

More: [Guard your agent runs](https://github.com/MykytaStel/repopilot/blob/main/docs/agent-guardrail.md).
