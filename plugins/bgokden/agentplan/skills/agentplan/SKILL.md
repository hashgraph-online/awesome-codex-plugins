---
name: agentplan
description: Plan and track work in AgentPlan. Use when a request has several dependent steps, needs parallel workers or the user's approval partway, may outlive this session, or when the user mentions AgentPlan or wants to resume an earlier plan.
---

# AgentPlan

Use the tools of the `agentplan` MCP server: `get_ready_tasks`, `create_project`, `create_tasks`, `claim_task`, `complete_task` and `update_plan`.

## If the tools are missing

This plugin needs the `agentplan` program, version 0.1.0 or later. Tell the user it isn't installed or couldn't start, and point them to https://github.com/bgokden/agentplan#get-started. Don't install it yourself unless they ask you to. They have to start a new session after installing it.

## Working with a plan

1. Call `get_ready_tasks` with no arguments. Continue a matching project, or call `create_project`.
2. Add tasks with `create_tasks`. Give each one instructions that a worker who hasn't seen this conversation could follow. Add a dependency only where a task needs another's result, so the rest can run in parallel.
3. Set `requires_approval` on tasks the user wants to check first, or that are hard to undo.
4. Give the user the dashboard link from the reply.
5. For each ready task: `claim_task`, do the work, then `complete_task` with the claim token. Put everything later tasks need in `result`.
6. If a task fails, complete it with outcome `failed` and say why, then retry it or change the plan with `update_plan`.
7. If a reply contains `next_step`, follow it before you finish.
