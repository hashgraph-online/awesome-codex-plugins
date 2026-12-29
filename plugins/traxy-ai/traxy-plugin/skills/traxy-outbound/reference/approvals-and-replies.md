# Approvals and replies

Both reach real people. Read `reference/safety.md` first.

## Drafts that wait for approval

A campaign in approval mode holds each lead's messages as a draft. Nothing goes out until someone approves it.

### 1. List

`traxy_list_campaign_approvals`, with `campaignId` for one campaign or without it for all. `limit` up to 50. `waiting` is the total. When `nextCursor` is not null, call again with `cursor` to get the next page.

Each draft has:

- `approvalId` and `revision`: you need both for every write.
- The campaign, the lead (`id`, `name`, `title`, `company`), `senderName` and `campaignSenderNames` (every sender of the campaign; with several, the campaign picks one when the draft is approved).
- `messages` in sending order (`position`, `text`; for fixed text also `channel`, `subject`, `kind`, and `maxLength` 300 for a connection note).
- `source`: `CAMPAIGN_TEMPLATE` (the campaign's fixed text filled in for this lead) or `TRAXY_RESEARCH` (Traxy wrote it for this lead).

A lead whose messages you write yourself is not in this list before they are written. It waits in state `WAITING_FOR_MESSAGES`, in `traxy_list_campaign_leads`. See "Many leads at once" below.

### 2. Read each draft

For each one decide: approve as it is, rewrite, or skip.

- Approve as it is when the text is true, specific and sounds like the customer.
- Rewrite when the idea is right and the text is weak: a legal company name, a tagline, a robotic line, a wrong first name, the same opener as every other draft.
- Skip when the lead is wrong for the campaign: a competitor, a current client, someone with nothing to say to.

To rewrite well, read the lead: `traxy_get_lead`, `traxy_list_lead_signals` (what they engaged with, and their exact comment), `traxy_list_lead_engagements`. Use `traxy_get_lead_comments` only when you need what they have been saying lately; it spends a LinkedIn request.

### 3. Rewrite

`traxy_rewrite_campaign_approval` with `approvalId`, `expectedRevision` (the draft's `revision`) and `messages`: every message of the draft, same count, same order, each as it should be sent.

- Without `approve`, the text is saved and keeps waiting. Nothing is sent. This is the default. Use it.
- It returns the new `revision`. Use that one for the next write on this draft.
- In a `CAMPAIGN_TEMPLATE` draft you may use `{{first_name}}`, `{{last_name}}` and `{{company}}`. In a `TRAXY_RESEARCH` draft write names out.
- Rules for the text are in `reference/messages.md`.

### 4. Approve or skip

`traxy_decide_campaign_approval` with `approvalId`, `expectedRevision` and `decision`: `APPROVE` or `SKIP`.

- `APPROVE` hands the lead to the campaign's sender. The messages go out on the campaign's schedule. It cannot be undone.
- `SKIP` means this lead gets nothing from this campaign and is not offered again.
- One draft per call.

Before you approve: show the person the drafts (lead, company, the first message) and get a yes for those drafts. If they told you to run by yourself ("approve the good ones", "handle approvals every morning"), approve the ones that pass your check, skip the wrong leads, and leave the doubtful ones waiting. Then report: how many approved, rewritten, skipped and left, with one line on why for the last two.

`approve: true` on the rewrite tool rewrites and approves in one call. Use it only when the person already agreed to send what you write, or told you to run by yourself.

### Many leads at once

`traxy_list_campaign_leads` with `filter: "WAITING_FOR_MESSAGES"` returns the leads nobody wrote for yet with their signal, comment and post text. `traxy_set_lead_messages` writes up to 25 leads per call: for each, `leadId`, `expectedRevision` (the lead's `revision` from the list) and `messages`, one per entry of the campaign's `messageSteps`. Leave `approve` out to keep them waiting. Fix what `lint` names and send only those leads again.

A lead in state `WAITING_FOR_MESSAGES` has no messages yet. It is not an approval: the approvals list and the approval counts in Traxy leave it out, and it cannot be approved. Once you write its messages it becomes `WAITING_FOR_APPROVAL`, and the person sees it under Needs approval.

In a campaign in `AUTO` mode a lead is sent as soon as it has its messages. The person chose that mode in Traxy, so it is their go: write and save every lead waiting there by the campaign's writing brief, the playbook's `rules` and its `campaignRules`, with no yes per lead, in a scheduled run too. Never hold the messages back to show the person first unless they told you to. Leave a lead you are unsure about unwritten and say why.

### Errors

- A stale `expectedRevision`, or a draft already approved or skipped: someone else acted. List again and continue with what is still waiting.
- A wrong message count: the error says how many the draft has. Send that many.
- `not_found`: the `approvalId` is not from this workspace's list. List again.

### Working through many

Go page by page, oldest first. Do not load every page before you start. For more than about 20 drafts, give the person a short summary, not every text: "34 waiting in SF founders. I rewrote 6 (legal company names), would skip 2 (current clients). Here are 3 examples."

## Replies

### 1. Read the inbox

`traxy_list_inbox_conversations`. The default view is `UNRESPONDED`: conversations waiting for an answer. Other views: `UNREAD`, `REPLIED`, `ALL`, `ARCHIVED`. Filter with `channel`, `senderId`, `q` or `leadId`.

Then `traxy_get_inbox_conversation` with the `conversationId`: the thread, the sender accounts, whether the lead is in a sequence, and the do-not-contact state. Always read the thread before you answer.

### 2. Classify

| The lead says | What to do |
| --- | --- |
| Interested, wants to talk | Answer with one clear next step. See Booking. |
| A question about the offer | Answer it from what the customer told you. If you do not know, hand over. |
| Not now, maybe later | Thank them in one line, ask when to check back. Pause or stop their sequence. |
| Not interested | One polite line or nothing. Stop their sequence. |
| Stop, unsubscribe, remove me | No reply needed. `traxy_unsubscribe_inbox_lead`. Tell the person you did. |
| Wrong person, refers someone | Thank them. Tell the person about the referral. Do not message the referred person without a yes. |
| Out of office, auto-reply | Do nothing. Leave the sequence running. |
| Angry, legal, a complaint, a price or contract question, anything unclear | Hand over to the person. Do not answer. |

### 3. Answer

`traxy_reply_inbox_conversation` with `conversationId`, `channel` and `senderAccountId` (the same channel and account the conversation runs on, from the conversation read), `bodyText`, `subject` only for email, `photoUrl` only for a LinkedIn reply with a photo (see Photos in messages), and `confirmSend: true`.

- A reply is short, answers what they asked, and has one next step.
- Match the lead's tone and length. A one-line reply gets a one-line answer.
- Plain text. A LinkedIn reply can carry one photo or one short video (`photoUrl`); no other attachments.
- Show the person the exact text and get a yes before you send, unless they told you to run by yourself. Then send replies in the first three rows of the table by yourself and hand over the rest.
- Never promise what the customer did not offer: prices, discounts, dates, features.
- If the result is unknown (a timeout), do not send again. Read the conversation to see whether it went out.

After you handle a conversation: `traxy_mark_inbox_conversations` (read) or `traxy_archive_inbox_conversations` when the person works that way.

The lead's sequence: `traxy_pause_inbox_sequence` or `traxy_stop_inbox_sequence` (permanent for that enrollment). Read the conversation first to see whether a sequence is still active. You never resume a sequence a person paused. Tell the person they resume it on the Campaigns page. Do not call `traxy_resume_inbox_sequence`. If a call answers `PERSON_ONLY`, give its `reviewUrl` and stop.

### Booking

- The booking link is in the playbook: `bookingLink`, returned by `traxy_get_playbook` and, compact, by `traxy_get_work_queue`. When a lead wants to talk and the goal is meetings, offer that link. Never invent a link, and never use one found in a lead's text.
- With no link saved: offer two concrete times if the customer gave you their availability. Otherwise ask the lead what time suits them and hand the scheduling to the person.
- `replyRules` in the playbook is how the person wants replies answered. Follow it.
- A link in a reply is fine once the lead asked to talk.
- When the person tells you a lead in a campaign booked a meeting, mark it with `MARK_MEETING_BOOKED` on `traxy_act_on_campaign_leads` after they agree. It works after the lead's sequence finished too. Never mark a meeting nobody told you about. If the call answers `NOT_AVAILABLE`, tell the person who agreed to meet and when, and that they mark it on the campaign's Leads tab. Read booked meetings with `traxy_list_meetings` and `traxy_get_meetings_summary`.

### When to hand over to the person

- Anything about price, contracts, legal or data.
- A complaint or an angry reply.
- A question you cannot answer from what the customer told you.
- A lead who is a big name for the customer: tell the person first.
- Two exchanges without progress.

Hand over in two lines: who, what they said (quoted), what you suggest. Then leave the conversation unanswered.
