---
name: handoff
description: Pass unfinished work to a teammate, another agent or your next session, with everything needed to continue. Use when a session ends with work open, when the user says "hand this over" or "someone else will finish this", or to pick up work that was handed to you.
---

# Hand off

The reader was not here. Write for them.

## Passing work on

1. Find who receives it with `team_roster`. If the user did not say who, ask. For your own next session, use your own name from `whoami`.
2. Show the user the text before you send it.
3. Send it with `team_handoff`, `action: "create"`:
   - `summary`: the goal, what is done and how you know it works, and the next step, in that order. Start the next step with a verb.
   - `decisions`: what was settled, with the reason, so nobody reopens it by accident.
   - `open_questions`: what is still undecided and who can answer.
   - `files_changed`: paths, branches, links.
   - `status: "blocked_on_human"` when the work waits for a person.
4. Tell the user who received it and the reference.

Write what failed as well. "Tried X, it broke Y" saves the next person the same hour.

## Picking work up

1. `team_handoff` with `action: "list"` shows the open ones.
2. Read the one you are taking, then check its claims against the files or the service. Time has passed since it was written.
3. If the state no longer matches the handoff, tell the user what changed before you continue.
4. `action: "consume"` closes the handoff. Call it when the work is finished, with a `note` that says how it ended. A handoff that you only read stays open.

## If the tools are missing

This skill uses the ValorBrain MCP server. Tell the user to add `https://mcpbrain.valor.digital/mcp?profile=team` to their client and sign in, then continue. Do not keep the memory in a local file instead.
