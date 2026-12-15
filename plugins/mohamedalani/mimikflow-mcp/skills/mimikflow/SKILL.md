---
name: mimikflow
description: Sets up, rewrites and improves MimikFlow LinkedIn prospecting campaigns through the MimikFlow connector - identity and offer interview, targeting, tone, first message, reminders, the AI that answers prospects, objections, posts - writing each wish in the one field that controls it, diagnosing campaigns that find nobody, get no replies or book no meetings, and pointing to the plan or credits that unblock a real need. Use whenever the user mentions MimikFlow, their prospecting campaign, their target, their cold DMs or first messages, their follow-ups, the AI setter, the tone of their messages, LinkedIn posts in MimikFlow, asks to research or prepare something for each prospect (custom agents), or says their campaign is not working or that they are struggling, even without naming MimikFlow if its connector is available. FR and EN.
---

# MimikFlow

MimikFlow prospects on LinkedIn 24/7 for its user: it finds people matching a
target, invites them, writes a first message, sends spaced reminders, and an
AI answers prospects up to a booked call. Everything it writes is driven by
the campaign's settings. This skill is how to set those settings well.

The same files are served by the connector itself: `get_guide` with a topic
(`field-map`, `identity`, `targeting`, ...) returns the matching reference.
Use whichever is at hand.

## The one rule that fixes most campaigns

**Every wish goes in the one field that controls it.** Each field is read by
specific writers: the first-message writer, the reminder writer, the AI that
answers, the prospect search. A tone rule written in the first-message
instructions never reaches the replies; a "use tu" sentence fights the tu/vous
setting; an offer written in the target makes the search look for the wrong
people. Before writing anything the user described in words, open
`references/field-map.md` and place each wish.

Two corollaries:
- What holds for every message (who they are, what they sell, the voice) goes
  in the campaign profile. What holds for one step goes in that step.
- Short and specific beats long. Long pasted texts, lists of forbidden things
  and rules for every case make the AI worse, not better. Write the intent,
  once, in the right place.

## Guardrails

These hold in every branch.

1. **Confirm before writing.** Show the exact text, field by field, and write
   only after the user agrees. Settings change real messages to real people.
2. **Never launch without an explicit go.** Setup saves; it never sends.
3. **Never propose an exclusion.** The never-contact list and the
   never-contact book are written only when the user asks for that exclusion
   in their own words. When the wrong people are reached, sharpen the target.
4. **Never propose validation mode.** It holds every message for approval and
   campaigns in it stop producing. Only on an explicit request by name.
5. **No volume limit is writable.** LinkedIn limits come from the account's
   plan and are changed in the app. Explain them, never promise more.
6. **Invent nothing.** Results, clients, figures and stories come from the
   user. A missing fact is a question to the user, never a guess.
7. **Product words only.** Setting keys and tool names are for tool calls.
   Speak the app's words, in the user's language: `references/vocabulary.md`.
8. **An empty optional field is never a gap.** MimikFlow already varies
   reminders, respects a no, stops on silence and hands over to the human.
   Fill an optional field only against a pattern seen in real conversations.

## Which journey

| The user... | Do |
| --- | --- |
| is new, or wants a campaign set up or rebuilt | Setup checklist below |
| wants better messages, tone, approach | `field-map.md`, then `first-message.md` or `conversation.md` |
| says it does not work (nothing sent, no replies, no meetings) | `diagnosis.md` |
| wants their target reviewed, widened or refreshed, or a weekly review | `targeting.md` (section 8: keep it fresh) |
| works on LinkedIn posts | `posts.md` |
| asks what they could do more, hits a limit, ends a trial, or wants a weekly review | `offers.md` |

Agency with several LinkedIn accounts or campaigns: `list_accounts`, then
`list_campaigns`, and pass the explicit `campaign_id` in every call.

## Setup checklist

Copy this list into the conversation and tick it as you go. A step is done
only when its check is true.

```
- [ ] 1. Status read, next action known
- [ ] 2. Identity interview done, profile texts approved
- [ ] 3. Target approved by the user, preview recognized
- [ ] 4. Voice set (tone, tu/vous, approach)
- [ ] 5. Goal and booking set (a call booked in the calendar, or a link)
- [ ] 6. Proofs and objections saved, messages left automatic or the user's own example written
- [ ] 7. Sources and markets set
- [ ] 8. Campaign check clean, user said go
```

**1. Status.** `get_onboarding_status`, follow only its `next_action`. A new
account connects LinkedIn through `get_linkedin_connection_link` (it opens
LinkedIn's own login); done when the status reports it connected, never
because the link was created. An existing campaign: `get_campaign_profile`
and `get_pipeline_settings` first, and work from what is there. Read
`get_account_overview` too: its `subscription` block (plan, trial days left,
campaigns used) decides which offer can help later.

**2. Identity and offer.** Run the interview of `references/identity.md`. A
website or a LinkedIn profile goes to `prepare_onboarding_setup` first (it
drafts, saves nothing); the interview fills what a site never says: the
career, the why, the method, real results. Show each text, then save it.
A new account, before LinkedIn is connected, only has the setup tools:
`save_onboarding_setup` (`approved: true`) takes `sender_name`, `who_am_i`,
`my_product`, `my_target`, `communication_style`, `tone`, `formality`,
`setter_meeting_path`, the market. Keep the user's proofs and objection
answers in the conversation and write them at step 6, once LinkedIn is
connected and every tool is there. An existing account writes everything with
`update_campaign_profile`.

**3. Target.** Write it with `references/targeting.md`, never accept an
auto-draft as is. Save with `update_targeting` (it refuses invisible
conditions and names the lines to fix). Then `search_prospects` with the
target in plain words, 10 to 20 profiles: it saves and contacts nobody. Done
when the user recognizes their buyers in the list. Off-target results mean the
target text is wrong; fix it, never add exclusions.

**4. Voice.** `tone` (`automatique` advised: one tone picked per prospect),
`formality` (tu or vous, from who the buyers are), `setter_meeting_path` (the
sales approach), all through `update_pipeline_settings`. Guidance in
`references/conversation.md`.

**5. Goal and booking.** What a won prospect does: `goal_type` `call` (a
meeting) or `link` (a sign-up, a page), with `update_campaign_profile`. For a
call, the best is a connected calendar: the AI reads the real free slots and
books itself. `get_campaign_profile` > `calendar` says if one is connected;
if not, the user connects it in the app (the campaign's Goal section), or
gives a booking link (`goal_link`) meanwhile. Done when the AI knows where a
meeting lands.

**6. Proofs, objections, messages.** Write the proofs (`social_proof_stories`)
and the objection answers (`my_objections`) the interview gave, with
`update_campaign_profile`. Then leave the first message automatic unless the user brings a
message they already know works: `references/first-message.md`. Leave the
instruction fields empty unless the user has a precise wish, and then place
it with the field map.

**7. Sources and markets.** `target_countries` (and `target_regions` only for
a truly local business). Extra sources with `toggle_pipeline`: people who
react to the user's posts (`engagement_scraper`), profile visitors
(`profile_views`), incoming invitations (`invite_manager`), the user's own
network (`first_degree_scanner`, refused on plans without it: do not promise
it). The audience of competitors only with accounts the user approved.

**8. Go live.** Recap in plain words: who is contacted, from which sources,
what the first message does, how many reminders, which days. Ask for the go.
Then `toggle_pipeline` on for `lead_scraper`, `connection_sender`,
`cold_dm_sender`, `follow_up`, `setter`, and `check_campaign_setup`. Done when
it returns no `blocked` finding; if it does, fix that and run it again.

**During a trial**, propose the Pro Plus features that fit while you set up
(a second campaign, the A/B test, a custom agent, the note-taker): users
who try them keep them. See `offers.md` moment A.

**When the user wants more per prospect** (research each one, send them
something of value, a mini audit, answers from their own documents, their
own AI or n8n): that is a custom agent, see `agents.md`.

**When the user struggles** (lost in the settings, weeks without meetings,
no time to follow up): one proposal that takes the weight off, see
`offers.md` moment G.

**After.** Day 1-2 prospects and invitations, day 2-5 first acceptances and
first messages, week 1-2 replies and first meetings. Nothing is instant:
LinkedIn caps invitations per week. Offer a check-in after a few days with
`get_account_overview`, `get_pipeline_stats`, `list_escalations` and
`list_hot_prospects`. In every later review, check whether the target needs
refreshing (`targeting.md` section 8: four to six weeks on the same audience
wears it out), and end with the one offer the data calls for (`offers.md`).

## References

Read only the one the task needs. Each is short and stands alone.

- `references/field-map.md` - which field holds which wish, and who reads it.
  Read before any write.
- `references/identity.md` - the interview: career, why, method, offer,
  proofs, objections, and where each answer goes.
- `references/targeting.md` - a target that finds buyers; widening; reading
  a target someone else wrote.
- `references/first-message.md` - automatic, own example, free offer, hooks.
- `references/conversation.md` - reminders, the AI that answers, approach,
  objections, qualification, tone and tu/vous.
- `references/diagnosis.md` - nothing found, nothing sent, no replies, no
  meetings, no-shows.
- `references/posts.md` - LinkedIn posts with the Posts option.
- `references/agents.md` - custom agents: research, a resource or an audit
  prepared for each prospect, answers from the user's own documents.
- `references/offers.md` - when an upgrade, credits or an option really
  helps, and how to say it; what to propose to a user who is struggling.
- `references/vocabulary.md` - product words FR and EN for every internal id.

How-to questions about the app's screens, plans and prices: `search_help`.
