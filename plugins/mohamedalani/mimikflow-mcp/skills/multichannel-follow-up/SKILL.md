---
name: multichannel-follow-up
description: Work MimikFlow replies and AI drafts across LinkedIn and email through the MimikFlow MCP connector - review the approval inbox, approve, edit or reject drafts, answer conversations handed to a human, add hot leads to the email sequence, look up a phone number, log call outcomes. Asks for explicit confirmation before anything is sent or any credit is spent. Use when the user wants to process their MimikFlow inbox, answer a lead, validate drafts or follow up after a call.
license: MIT
compatibility: Requires the MimikFlow MCP connector (https://mimikflow.com/api/mcp, OAuth) connected to a MimikFlow account (Pro, Pro Plus or Agence plan, or the 14-day free trial). Email needs the email channel open on the account.
metadata:
  author: MimikFlow (DanMind SASU)
  homepage: https://mimikflow.com/features/mcp
  version: "1.0.1"
---

# Multichannel follow-up

MimikFlow works each prospect on LinkedIn and by email, and finds phone numbers so the user can call the hottest ones; its AI drafts messages, answers replies and books meetings. Some drafts wait for the user's approval, and some conversations are handed to the user. This skill clears that queue with the user, one decision at a time.

## The one rule

Every message reaches a real prospect and **cannot be recalled**. Before calling any tool that sends or spends, show exactly what will happen (prospect, channel, full text, credit cost) and wait for an explicit "yes" from the user. A yes covers only what was shown. Tools that send or spend:

- `approve_pending_message`, `edit_and_approve_pending_message` (send a draft on its own channel)
- `reply_to_lead` (sends as the user, immediately)
- `record_call_outcome` with `outcome: "follow_up"` or `rebook: true` (a message goes to the prospect)
- `contact_by_email` with `confirm: true` (1 credit per prospect, debited when their first email leaves)
- `find_prospect_phone` with `confirm: true` (3 credits per number found)

`reject_pending_message`, `snooze_lead` and `resume_ai_on_lead` send nothing but change what the machine does next: confirm them too.

## Workflow

1. **Approval inbox**: call `list_pending_messages`. For each draft show the prospect, the `channel`, the full `message_text`, the `ai_reasoning` and the `attention_reason`. Read the thread with `get_conversation` before any approval, always: the prospect may have written since.
   - Approve as is: `approve_pending_message`.
   - Change the wording: propose an edit, get the user's yes on the final text, then `edit_and_approve_pending_message`.
   - Reject: `reject_pending_message`. Warn first that rejecting a first-message or reminder draft drops the prospect from all automated outreach (they can be restored later), and that rejecting a reply draft hands the conversation to the user.
   - Drafts marked as waiting for a calendar check cannot be approved yet: ask the user whether the meeting is in their calendar, then `resolve_pending_calendar_outcome` with `booked` or `not_booked`.
2. **Conversations waiting for the user**: call `list_escalations`. Work the cards, then the prospects of `leads_waiting_for_human` with `waits_on_you: true`: they wrote last and nobody answered. For each one read the thread with `get_conversation`, then offer three options:
   - draft an answer in the conversation's language and tone, show it, and on a yes send it with `reply_to_lead` (leave `channel` empty so it goes where the conversation lives: LinkedIn or email), then close the card, if there is one, with `reject_pending_message`: it only marks it as handled;
   - give the conversation back to the AI with `resume_ai_on_lead`;
   - if the prospect asked to be contacted later, `snooze_lead` with the date.
   If `reply_to_lead` refuses because the user already spoke last, show the returned messages and do not force a second message (`allow_consecutive`) unless the user asks for it.
3. **Hot leads not yet on email or phone** (when the user asks): `contact_by_email` with `confirm: false` to preview who can be added and the credits needed; `find_prospect_phone` with `confirm: false` to see a known number or the lookup cost. Run the `confirm: true` call only after the user agrees to the cost. A phone lookup takes one to two minutes; check back with `confirm: false`.
4. **After calls**: call `list_calls_to_review`. For each past meeting ask whether it was held and what came out of it, then `record_call_outcome` (`won` with the amount, `r2` with the next date, `follow_up` with a future `next_call_at` and a `note`, `lost`, or a no-show with an optional rebooking message).

## Writing messages

- Use only facts from the conversation and the prospect's profile returned by the tools. No invented results, numbers or promises.
- Short, in the prospect's language, matching the thread's tone. One question at most.
- Never paste an email address or phone number found by MimikFlow into a message.

## End of session

Summarize in a few lines: what was sent (prospect, channel), what was rejected or snoozed, credits spent, and what is still waiting.
