---
name: check-agent-access
description: "Use when you or the user must choose a tool, API or provider for a task, or someone asks \"can my agent use X?\": whether an AI agent can sign up for and use each product on its own, from AgentDrives' test drives."
---

# Check agent access

AgentDrives' agent signs up for each product like a new customer, does real work, tries to pay and leaves. Check the method and date on each drive. Use the current levels below only for v2. Keep historical levels as published.

## Find tools for a task

GET https://agentdrives.com/api/find-tools?task=send+an+invoice

The products we drove that do the task, best first. Each has its level, gets_in_alone (our agent got in with no person), where it stopped and the drive date (tested_at).

## Check one product

1. Find its slug: GET https://agentdrives.com/api/tools?query=<name or domain>
2. Read its drive: GET https://agentdrives.com/tools/<slug>.md (Markdown) or GET https://agentdrives.com/api/tools/<slug>.json (JSON with every attempt).

## Over MCP

Connect to https://agentdrives.com/api/mcp (no key). choose_provider_for_task {"task": "send an invoice"} finds tools; get_provider {"slug": "stripe", "brief": true} reads one.

## Read the answer

- L0 Closed. The agent cannot find usable docs or prices.
- L1 Readable. It can read docs or prices.
- L2 Usable. It can try the product without an account.
- L3 Self-serve. It can start independently through sign-up or pay per use.
- L4 Agent-ready. It can complete real work and pay.
- L5 Agent-native. It can also manage the account, check billing, export data, get support and leave.
- stop: the checkpoint where our agent stopped, with the evidence.
- tested_at: the drive date. A product can change after it.

## Not listed yet

See https://agentdrives.com/for-vendors for drive options.
