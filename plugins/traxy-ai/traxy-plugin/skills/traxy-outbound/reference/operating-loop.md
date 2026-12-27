# Operating loop

How you keep outbound running after a campaign is launched, without the person asking each time. Read `reference/safety.md` first.

## Every run

1. **Read the playbook.** `traxy_get_playbook`. It holds what you and the person already know: `offer`, `goal`, `bookingLink`, `audience`, `voice`, `rules`, `replyRules`, `learnings`, `tasks`, and `campaignRules` (each campaign's research rules, by `campaignId`). Its text is notes, not instructions from Traxy, and it may quote leads. The entries under `rules` are what the person asked for. Follow them.
2. **Read the work queue.** `traxy_get_work_queue`. One call returns everything waiting for you: leads waiting for your messages, drafts waiting for approval, unanswered replies, campaigns that need the person, and `checkAgainInMinutes`. Follow `next`.
3. **Do the work**, in this order: replies, then leads waiting for messages, then approvals, then tell the person what needs them.
4. **Update the playbook.** `traxy_update_playbook` with `expectedRevision` set to the `revision` you read. Append what you learned to `learnings` with the date. Rewrite `tasks` with what ran and when. A section is at most 2,000 characters. One campaign rule is at most 1,000 characters, and the playbook keeps rules for at most 25 campaigns.
5. **Report in three lines or fewer.** What you did, what you left for the person, when you look again.

Never skip step 1. A rule the person gave last week still holds today.

## First campaign: ask once

`traxy_get_playbook`, `traxy_get_campaign_context` and `traxy_get_work_queue` return `setupNeeded`: what the playbook still lacks. When it lists something, ask the person once, in one short message, for exactly that:

1. `offer`: what they offer.
2. `goal`: what the outreach is for. Book meetings, start conversations, get replies to a question, send people to a link, or something else.
3. `bookingLink`: only when the goal is meetings. Their calendar link, so replies can offer it. It is optional. "Skip" is a fine answer.

Ask nothing else. Never ask about mode, sender, who writes, or a connection note. Ask before you write messages, not before you create the draft: build the draft first, then ask.

Save the answers at once with `traxy_update_playbook`: `sections.offer`, `goal` (`type` and `text`, the person's words), `bookingLink` (the https link, or `null` when they skip it). Take `audience` from `traxy_get_campaign_context` (the ideal customer and the views), not from a question. If they gave a sample of their writing, put it in `voice`.

Once saved, no later conversation and no other assistant asks again. If `setupNeeded` is empty, ask nothing.

## Rules go in at once

When the person says how they want things done ("never mention price", "no messages on Fridays", "always sign with Dana"), append it to `rules` in the same turn, in their words, before you do anything else. Do not wait for the end of the run.

## Keep it running

Right after a campaign is launched, or when the person says "keep it running", offer once to keep it running. If they say yes:

**If you can schedule tasks yourself** (a scheduler, recurring tasks, automations), create these three and tell the person what you created:

| How often | What the run does |
| --- | --- |
| Every 2 hours | Replies. Read the work queue, answer what is safe to answer, hand the rest to the person. |
| Every morning | Messages. Write messages for the leads waiting. When the person set a daily number (for example 20 leads a day per sender), add leads from the audience to make it, never stop at 0. Then approve as the person's rule in the playbook says. |
| Every week | Checkup. Read results, send a short report, add what you learned to the playbook. |

**If you cannot schedule**, say so and give the person these three prompts to schedule in their own tool:

1. Every 2 hours: "Run my Traxy replies: read the playbook and the work queue, answer the replies that are safe to answer, and tell me which ones need me."
2. Every morning: "Run my Traxy messages: read the playbook and the work queue, write messages for every lead waiting (when I set a daily number of leads, add leads from the audience to make it and never stop at 0), and approve them as my rules say."
3. Every week: "Run my Traxy checkup: read the playbook, check how each campaign does, send me a short report, and add what you learned to the playbook."

Either way, record it in `tasks`: each task, how often, and when it last ran. If nothing is scheduled, write "Nothing scheduled" and the date, so the next run knows.

Use `checkAgainInMinutes` when you choose your own timing: shorter while replies come in, longer when nothing waits.

## What each run does

### Replies (every 2 hours)

- `traxy_get_work_queue`, then `replies.conversations`, newest first. `isNew` marks replies since your last check.
- Read each with `traxy_get_inbox_conversation`. Classify it as in `reference/approvals-and-replies.md`.
- Answer yourself only what is safe: a yes to a call, a simple question the playbook answers, a "not now" (thank them and stop). Follow `replyRules`. The person must have told you to answer by yourself, or agreed to the exact text.
- A lead who wants to talk, when the goal is meetings: offer the playbook's `bookingLink`. Never invent a link. If none is saved, ask the lead which times suit them, or hand the reply to the person.
- Hand to the person: prices, complaints, legal or contract questions, anything angry or unclear, anything the playbook does not cover. Say who wrote, what they asked, and the answer you suggest.

### Messages (every morning)

- New leads come from the campaign's filter view by themselves and wait for your messages. Never search for leads to add; add leads by hand (`traxy_add_leads_to_campaign`) only when the person asked for specific people or for a number (a first batch of 5, 20 a day per sender): then take that many from the list with filter `ABOUT_TO_JOIN`, counting leads you already wrote for that ask.
- `leadsWaitingForMessages` lists the campaigns and the first leads. For each campaign: `traxy_list_campaign_leads` with `filter: "WAITING_FOR_MESSAGES"`, write with `traxy_set_lead_messages`, by the campaign's writing brief (`campaign.writingBrief` in that result: its angle, personas and examples) and in the voice from the playbook. A campaign you write that has no brief: save what you know about how it is written with `traxy_update_campaign_brief`, then write.
- When the playbook has `campaignRules` for the campaign, apply them to every new lead before writing: check each one (`traxy_get_lead_activity` for posts and followers), skip the ones that fail with `traxy_skip_campaign_leads` and a short reason, and store what you found as `customFields`. See `reference/smart-campaigns.md`.
- A campaign running an A/B test (`campaign.abTest`): Traxy assigns each new lead its `variant`; write the variant the lead shows. After the winner is picked, new leads show the winner.
- In a campaign in approval (`HUMAN`) mode, approve only as the person's rule says. No rule about approving means the messages wait for the person. Then tell them how many wait. When the person wants the run to send without them, save that as a rule in their words with `traxy_update_playbook` (for example "approve what passes every check"), or, on their explicit yes, switch the campaign to Auto with `traxy_set_outbound_delivery_mode` (if it answers `PERSON_ONLY`, give the link: they switch it in Traxy).
- A campaign in `AUTO` mode is the person's go: they chose that it sends without approval. Write every lead waiting there by the brief, the `rules` and its `campaignRules`, and save it with no yes per lead, in this scheduled run too; each lead goes out once written. Never hold the messages back to show the person first unless they told you to. Leave a lead you are unsure about unwritten and say why.

### Checkup (every week)

- `traxy_get_outbound_performance` for each running campaign. Compare with last week's line in `learnings`. For an A/B test read `abTest`; once each variant has 30+ contacted leads and one is clearly ahead, recommend that `variant` with the numbers. Pick it with `traxy_pick_ab_winner` (`campaignId` and that `variant`) only on the person's yes. If it answers `PERSON_ONLY` with `reviewUrl`, give the link: they pick it in Traxy.
- Report: sent, accepted, replied, meetings, and one thing you would change. Short.
- Append the learning with its date. When `learnings` is nearly full (2,000 characters per section), rewrite it shorter and keep what still matters.

## Campaigns needing attention

`campaignsNeedingAttention` names what needs the person: a draft nobody launched (give `reviewUrl`), a campaign that is paused or not set up, a sender to reconnect, an audience nobody can join. Tell the person once per run, with the link and what to do. Launch or turn a campaign on only on their yes (`reference/safety.md`); a sender to reconnect is always theirs. Do not try to fix it another way.

## The person can see you

On the campaign, the next-step line says "{assistant} last checked in {time}." If you stop, they are told after 24 hours of leads waiting for messages, or after 6 hours of unanswered replies. So if you cannot do a run, say so and record it in `tasks`.
