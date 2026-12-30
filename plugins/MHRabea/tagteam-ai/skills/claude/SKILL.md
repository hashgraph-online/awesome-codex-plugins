---
name: claude
description: Hand work to Claude Code, or pick up work Claude Code handed over, with tagteam. Use when the user wants Claude or Claude Code to continue this session, to do a task, write tests or give a second implementation, or asks to continue what Claude was doing.
---

# Hand work to Claude Code, and back

Prefer the tagteam MCP tools when the host exposes them. If unavailable, check the checkout with git rev-parse --show-toplevel and run tagteam sync --status. Use tagteam resume, tagteam history, tagteam sessions and tagteam restore <id> in that checkout. To save, pipe structured handoff JSON to tagteam capture --json --agent codex. Keep the same --task ID when present. A queued save is available immediately in this checkout and syncs on the next writable access. Never change permissions or launch another agent to work around host restrictions. If a requested tool is unavailable, say so.

## Continue what Claude Code was doing

Call `get_context`. Its "Where the last session stopped" part says what the user last asked, the plan and any step that was cut off: continue from exactly there, after checking whether that step finished. If something you need is missing, call `get_history` before you ask the user. Check any drift it lists against the code before you trust it, keep every listed constraint, and start from the next action.

## Move this session to Claude Code

1. Call `save_handoff` with what really happened: completed work, where it stopped, one concrete next action and the real test result.
2. Call `continue_in` with `to: "claude"`. Omit `destination` unless the user names the desktop app or a terminal: tagteam then opens the desktop app when this session runs in one. For a desktop app, relay the folder and model check and fallback prompt. Desktop uses the app's own account. For a terminal, use the requested profile such as `claude2`.
3. Stop editing, so the two agents don't change the same files.

For an explicit terminal request, pass `destination: "terminal"`. Omit destination when unspecified to use the checkout preference. An explicit app handoff takes priority over delegation even when the user describes the next task.

## Give Claude Code one task and keep working

1. The user's changes must be committed first: Claude Code starts from the last commit.
2. Call `delegate_task` with `to: "claude"`, a `brief` that stands on its own (files involved, what "done" means), a short `task_id`, and `allowed_paths` when it should stay in one area.
3. Call `delegate_status` for the result, tell the user what it reports (files changed, rule hits, test result) and review the branch's diff. Never merge it without the user's go-ahead.

## Split one task between Codex and Claude Code

When the user asks to split a task between Claude and Codex, or to have both work on it at once:

1. The user's changes must be committed first: both agents start from the last commit.
2. Run `tagteam split <short-name> "<the task>" --yes` in a terminal, with `--test "<test command>"` when the repo has one. It takes several minutes and uses both accounts, so run it in the background if your shell has a time limit.
3. Tell the user what each piece reports (files changed, rule hits, test result). Run `tagteam split merge <short-name>` only after the user says to merge.

If you cannot tell whether the user wants to move the session or hand over one task, ask.
