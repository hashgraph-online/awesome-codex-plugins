---
name: hot-leads-daily-rundown
description: Morning sales rundown from a MimikFlow account through the MimikFlow MCP connector. Lists the hot leads and why they are hot (dated buying signals, post engagers, profile visitors), who to call first, which AI drafts wait for approval, which conversations need a human answer, and today's meetings. Use when the user asks for their daily rundown, hot leads, who to call, what to approve, or "what's on my plate today" in MimikFlow. Read-only, nothing is sent or spent.
license: MIT
compatibility: Requires the MimikFlow MCP connector (https://mimikflow.com/api/mcp, OAuth) connected to a MimikFlow account (Pro, Pro Plus or Agence plan, or the 14-day free trial).
metadata:
  author: MimikFlow (DanMind SASU)
  homepage: https://mimikflow.com/features/mcp
  version: "1.0.1"
---

# Hot leads daily rundown

MimikFlow is an AI SDR: it finds hot leads (dated buying signals such as fundraising, hiring or a new role; people who reacted to the user's posts or a competitor's; profile visitors) and works them across LinkedIn and email, finds their phone numbers for a call list, and books the meetings. This skill turns that account into a short morning brief. It only reads.

## Before you start

- The MimikFlow MCP tools must be available (for example `list_hot_prospects`). If they are not, tell the user to connect the remote server `https://mimikflow.com/api/mcp` in their client and approve the OAuth screen, then stop.
- Answer in the user's language. Quote names, signals and dates exactly as the tools return them; never invent a signal, a date or a reason.

## Steps

1. **Account health**: call `get_account_overview`. If LinkedIn is disconnected or a main step is off (search, invitations, first messages, follow-ups, the AI that answers), put it first in the brief in one line. An optional source that is off or locked is normal: say nothing.
2. **Hot leads**: call `list_hot_prospects` (no `campaign_id`, so the whole account). Keep the order it returns (hot first, then warm). For each of the top 5 to 10 prospects, note:
   - who (name, role, company);
   - why now: each signal with its date (profile view, reaction or comment on a post, with whose post; funding, hiring, launch, new leadership);
   - where things stand: already contacted or not, waiting for the user's answer, phone known or not;
   - the suggested actions the tool returns, with their price in credits.
3. **Who to call**: from the same answer, list the hot prospects with a known phone number first. For those without one, mention that a number lookup exists (`find_prospect_phone`, 3 credits per number found, France and USA only) but do not start it.
4. **Drafts to approve**: call `list_pending_messages`. Give the total, then for the oldest few: prospect, `channel` (LinkedIn or email), one line of the draft and its `attention_reason`.
5. **Conversations waiting for a human**: call `list_escalations`. Name who waits: each card (`prospect_message`, `reason`, `channel`), then the prospects of `leads_waiting_for_human` where `waits_on_you` is true (`replies_waiting` is their total). `leads_waiting_total` also counts the ones the user already answered: never give it as people waiting.
6. **Meetings**: call `list_meetings` for upcoming meetings, and `list_calls_to_review` for past calls with no outcome recorded yet.
7. **Credits** (only if a suggested action costs credits): call `get_credits` and give the balance.

## Output format

Keep it scannable, under about 25 lines:

```
Account: <one line, or "all good">
Call today: <name, company> - <signal, date> - <phone known / lookup possible>
Answer: <n> conversations waiting for you (<names>)
Approve: <n> drafts (<oldest: name, channel>)
Meetings: <today and upcoming> | <n> past calls to log
Suggested next steps: <2-3 concrete actions, with credit cost if any>
```

## Rules

- This skill sends nothing and spends nothing. Do not call `approve_pending_message`, `reply_to_lead`, `contact_by_email` or `find_prospect_phone` with `confirm=true`, `buy_credits`, or any other write tool here.
- When the user wants to act on the brief (approve drafts, answer a lead, add a lead to the email sequence, look up a number), switch to the `multichannel-follow-up` skill, which confirms every send with the user first.
- If a tool returns an error or a plan restriction, report it plainly and continue with the other sections.
