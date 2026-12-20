---
name: traxy-lead-flow
description: Each day, check that today's lead volume is on pace for the day's target. Read the status, say whether the workspace is behind, and diagnose a low day. Fix it only after the person agrees. Use it when the user asks if leads are on pace, why volume is low, or for the daily lead check.
metadata:
  version: "1.6.28"
---

# Traxy lead flow

Skill version 1.6.28. It needs the traxy MCP server connected. Use only the tools your connection lists.

Once a day, check whether lead volume is on pace. The day's target is the one Traxy already set for each lead-finding automation. You do not invent a target and you do not count leads by paging through them.

## The daily check

1. Call `traxy_get_lead_flow` with no arguments. If your client only calls listed tools, `traxy_find_tools` with that name, then `traxy_call_tool`. Follow the result's `next`.
2. Tell the person the workspace status, today's target and how many leads are in, using the numbers the tool returned. `evenDailyPace` is the plan's monthly leads divided by 30. It is not the automation's own target. Say which number you mean.
3. `ON_TARGET` or `ON_PACE`: stop. Change nothing. When `expectedByNow` is 0, the day has barely started. Say the target and do not treat zero leads as a failure.
4. `NO_CAPACITY`: the plan has no leads left. Say when it resets. Do not start a run.
5. `PAUSED`: name the automation. The person resumes it in Traxy. You do not.
6. `NO_AUTOMATION`: say there is no lead-finding automation delivering. Do not create one from this skill.
7. `BEHIND`: name the shortfall (`behindBy` against this time of day, `shortfall` against the full target). Then look, in this order, and say only what a tool shows.
   - `traxy_get_active_icp`. A Required criterion that the leads miss is a tight ideal customer. Propose making it Preferred, or widening its values. Do not call `traxy_update_active_icp` until the person agrees. That change is the account skill's job once they agree. It shapes new leads only.
   - `traxy_list_watchlist_profiles` with `entityType` PERSON and `sort` `qualifiedLeads`. If tracked people bring no leads, say so. Adding and pruning creators is the creators skill. Do not remove a profile here.
   - `traxy_get_discovery_agent_settings`. If scheduled runs are off, say so. Turn them on only if the person asks.
   - `traxy_get_sync_status` and `traxy_get_latest_qualification_run`. A stale sync is a fact. Say when it last ran.
   - `traxy_get_pipeline_capacity` before you say the agent cannot run. Use its reason.
8. Starting a run (`traxy_start_agent_run`) spends pipeline capacity. Do it only after an explicit yes.

A `targetSource` of `computed` means the number is the one the next delivery would store: today has no recorded target yet, the plan's capacity changed, or the new period is not stored yet. `recorded` is the target delivery is already using, and it still matches this period. Do not add the two.

## Limits that always hold

- If you write a lead's messages, at most 5 texts per lead.
- You never resume a sequence a person paused. Do not call `traxy_resume_inbox_sequence`. Tell them they resume it on the Campaigns page. If a call answers `PERSON_ONLY`, give its `reviewUrl` and stop.
- Mark a meeting booked only when the person tells you a lead in a campaign booked one. Use `MARK_MEETING_BOOKED` on `traxy_act_on_campaign_leads` after they agree. Otherwise do not say one was booked. Tell the person who agreed to meet and when. If the call answers `NOT_AVAILABLE`, they mark it on the campaign's Leads tab.

Never show tool names, ids or raw errors to the person.
