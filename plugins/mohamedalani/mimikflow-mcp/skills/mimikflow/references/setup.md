# Set up, redo or launch a campaign

From nothing to a campaign that runs, in eight steps, each with the check that
says it is done. An existing campaign goes through the same list, starting
from what is already there.

## Contents

1. The checklist
2. The steps
3. What the first weeks look like
4. During the trial
5. When it drags on

## 1. The checklist

Copy it into the conversation and tick it as you go.

```
- [ ] 1. Status read, next action known
- [ ] 2. Who they are and what they sell, approved
- [ ] 3. Target approved, buyers recognized in the preview
- [ ] 4. Voice chosen
- [ ] 5. Goal set, and where a meeting lands
- [ ] 6. Proofs and objections saved
- [ ] 7. Markets and sources set
- [ ] 8. Check clean, user said go
```

Two or three questions at a time, never a form. The texts are yours to write
and theirs to correct: show a finished proposal rather than ask for one.

## 2. The steps

**1. Status.** `get_onboarding_status`, and follow only its `next_action`. It
says what is missing: the campaign, LinkedIn, or nothing. LinkedIn is
connected through the link of `get_linkedin_connection_link`: it opens the
secure page of MimikFlow's connection provider, where they sign in to
LinkedIn. It is done when the status says so, never because the link was
created. An existing campaign: `get_campaign_profile` and
`get_pipeline_settings` first, and work from what is there.

**2. Who they are, what they sell.** A website or a LinkedIn profile goes to
`prepare_onboarding_setup` first: it drafts, saves nothing. Then ask what no
site ever says (the career, the why, the method, a client's real figure) with
`identity.md`. Show each text, save it on their yes.

Before LinkedIn is connected, only the setup tools are there.
`save_onboarding_setup` (`approved: true`) takes `sender_name`, `who_am_i`,
`my_product`, `my_target`, `communication_style`, `tone`, `formality`,
`setter_meeting_path` and the market. Keep the proofs and the objections for
step 6. Later, the texts go through `update_campaign_profile`, the target
through `update_targeting`, and the menus (`tone`, `formality`,
`setter_meeting_path`) and the market through `update_pipeline_settings`.

**3. Target.** Write it with `targeting.md`; a draft made by an AI is a start,
never the end. Save with `update_targeting`: it refuses the conditions nobody
can see on a profile and names the lines to rewrite. Then `search_prospects`
with the target in plain words, 10 to 20 people: it saves and contacts nobody.
Done when the user recognizes their buyers. If they do not, the target text is
wrong: fix it, never add exclusions.

**4. Voice.** The advised choice is to let the AI choose: `tone`
`automatique`, and `formality` from who the buyers are. If they want it to
write like them, `start_voice_import` once LinkedIn is connected
(`conversation.md` section 1). `setter_meeting_path` is how the AI brings
people to the meeting.

**5. Goal and booking.** What a won prospect does: `goal_type` `call` or
`link` (a sign-up, a page), with `update_campaign_profile`. For a call, a
connected calendar is by far the best: the AI reads the real free slots and
books them itself, about twice as many meetings as with a simple link.
`get_campaign_profile` > `calendar` says whether one is connected. It is
connected in the app: « Relier mon agenda » / "Connect my calendar" in the
menu, or the campaign's Objectif / Goal. Meanwhile, a booking link in
`goal_link` does the job.

**6. Proofs, objections, messages.** `social_proof_stories` and
`my_objections`, with `update_campaign_profile`. Then leave the first message
automatic, unless the user brings one they already know works
(`first-message.md`), and leave the instruction fields empty unless they have
a precise wish.

**7. Markets and sources.** `target_countries`, and `target_regions` only for
a truly local business. The warm sources with `toggle_pipeline`: people who
react to their posts (`engagement_scraper`), who view their profile
(`profile_views`), who invite them (`invite_manager`). Two others need Pro or
the trial: their own network (`first_degree_scanner`) and the audience of
their competitors (`prospecting.md` section 6).

**8. Go.** Say in five lines what is about to happen: who is contacted, from
where, what the first message does, how many reminders, on which days. Ask for
the go. Then switch on `lead_scraper`, `connection_sender`, `cold_dm_sender`,
`follow_up` and `setter` with `toggle_pipeline`, and run
`check_campaign_setup`. Done when no finding is `blocked`.

## 3. What the first weeks look like

- **Within minutes**: the first prospects, then the first invitations. They
  leave every day from 8 am to 11 pm.
- **2 to 5 days**: most of the acceptances. The first message follows, on its
  own.
- **Around day 2**: usually the first reply.
- **Between day 2 and day 11**: usually the first meeting, when a campaign
  books some; 8 times out of 10, before day 14.

These are the delays seen on campaigns that book, never a promise. LinkedIn
caps the invitations of a week, so nothing speeds it up. Offer to look again
in a few days with `daily.md`; two weeks without a meeting call for
`diagnosis.md`, before they lose patience.

## 4. During the trial

The trial runs at the Pro Plus level. Propose what fits, as something to use
now and not as a sale: a second campaign for a second audience, the A/B test
of two first messages, a custom agent, the note-taker. `offers.md` moment A.

## 5. When it drags on

A setup that goes round in circles (the same text rewritten three times, a
target that never feels right) is usually an offer that is not clear yet. Say
it kindly, choose the version closest to a client they already have, launch,
and let the first conversations decide: they teach more than another rewrite.
