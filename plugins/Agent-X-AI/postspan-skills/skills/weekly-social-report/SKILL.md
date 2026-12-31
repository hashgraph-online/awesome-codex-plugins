---
name: weekly-social-report
description: Write a short social media report from real PostSpan numbers, with what worked, what didn't and what to do next. Use when the user asks how social is doing, wants a weekly or monthly report, or needs one for a client.
---

# Weekly social report

Requires the PostSpan MCP server (https://mcp.postspan.io/mcp). If its tools are missing, point the user to https://postspan.io/agents.

## Steps

1. **Settle the scope:** period (7, 30 or 90 days, default 7) and, if there are several workspaces, which client.
2. **Get the numbers.** Call `social_get_insights` with that period. Use its `report` for the section order, charts and rules. Call `social_get_metrics` only for a comparison the report doesn't include.
3. **Write the report** in this order:
   - **In one sentence:** the most important change, with its number.
   - **Numbers:** a small table of this period against the last one.
   - **What worked:** up to three posts, each with its number, its link and one likely reason, labelled as a guess.
   - **What didn't:** be plain about it.
   - **Next week:** up to three actions. `social_list_next_actions` gives suggestions with reasons.
4. **Offer one follow-up:** turn the best post into a draft for another connected network.

## Rules

- Every number must come from a tool result in this conversation. Leave out anything missing and say it wasn't available. Never write 0 for a missing number.
- Daily reach added up is not unique people. Label it as a sum of daily reach.
- Don't claim a cause from a handful of posts. Say how many posts a comparison rests on.
- Don't run a next action without the user's yes.

## Example

> Write this week's social report for Northwind.
