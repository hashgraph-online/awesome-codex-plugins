---
name: claude
description: Hand work to Claude Code, or pick up work Claude Code handed over, with tagteam. Use when the user wants Claude or Claude Code to continue this session, to do a task, write tests or give a second implementation, or asks to continue what Claude was doing.
---

# Hand work to Claude Code, and back

Use the tools of the `tagteam` MCP server. They run outside the sandbox; the same commands in your shell usually cannot save or reach the network. If the server is missing, tell the user to run `npm install -g tagteam-ai` and restart.

## Continue what Claude Code was doing

Call `get_context`. Its "Where the last session stopped" part says what the user last asked, the plan and any step that was cut off: continue from exactly there, after checking whether that step finished. If something you need is missing, call `get_history` before you ask the user. Check any drift it lists against the code before you trust it, keep every listed constraint, and start from the next action.

## Move this session to Claude Code

1. Call `save_handoff` with what really happened: completed work, where it stopped, one concrete next action and the real test result.
2. Call `continue_in` with `to: "claude"`. It opens Claude Code in a new window on that handoff. Use another profile name, such as `claude2` or `codex2`, when the user names another account.
3. Stop editing, so the two agents don't change the same files.

## Give Claude Code one task and keep working

1. The user's changes must be committed first: Claude Code starts from the last commit.
2. Call `delegate_task` with `to: "claude"`, a `brief` that stands on its own (files involved, what "done" means), a short `task_id`, and `allowed_paths` when it should stay in one area.
3. Call `delegate_status` for the result, tell the user what it reports (files changed, rule hits, test result) and review the branch's diff. Never merge it without the user's go-ahead.

If you cannot tell whether the user wants to move the session or hand over one task, ask.
