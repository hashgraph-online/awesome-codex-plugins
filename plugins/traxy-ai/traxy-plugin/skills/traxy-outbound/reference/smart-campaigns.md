# Research rules, variables, branches and A/B tests

How to run a campaign that decides per lead: who gets a message, what it says, which way the sequence goes, and which version wins. Read `reference/safety.md` first.

## Research rules: check, skip, write

When the person gives a rule that needs research ("only people with more than 5 original posts in the last 30 days, not reposts", "1,000+ followers", "skip agencies", "only companies that are hiring"), you check each lead yourself. Traxy does not filter on most of these.

1. **Filter what Traxy can.** Followers are a view field: put `minFollowers` (and `maxFollowers`) in `traxy_build_audience`, so the view keeps only those leads, new ones included. Titles, places, industries, company size, signals and the ICP match are filters too.
2. **Check the rest per lead.** For posting activity call `traxy_get_lead_activity` with the leads (up to 25 a call) and the rule's window (`days`, 1 to 90, default 30). It returns `originalPosts` and `reposts` in the window (a repost never counts as original), the last post dates, the latest posts, and `followers` and `connections`. For other signals use the lead tools. `postsStatus: "UNAVAILABLE"` means LinkedIn did not answer: check that lead later, never count it as zero.
3. **Skip the leads that fail.** `traxy_skip_campaign_leads` with each lead and a short, factual reason that names the rule: "2 original posts in 30 days (rule: 5+)", "640 followers (rule: 1,000+)". The person sees "Skipped by <your name>: <reason>" in Traxy. It works for leads waiting for their messages or for approval, and for leads of the campaign's views that have not started. A lead already queued or in the sequence is refused (`ALREADY_STARTED`): once the person agrees, pause or remove it with `traxy_act_on_campaign_leads` (`confirm: true`; on a listed-only client, `traxy_call_changing_tool`), or fix its messages not sent yet with `traxy_set_lead_messages` and `confirmStarted: true`. `RESUME` there continues a lead you paused. It does not resume an inbox sequence a person paused.
4. **Write for the rest.** Use what you found (see Variables below). Each lead takes at most 5 message texts.
5. **Save the rule.** `traxy_update_playbook` with `campaignRules: {"<campaignId>": "<the rule, one line, with the threshold and how you check it>"}`. Every run (yours, a scheduled one, another assistant's) reads the playbook and applies the rule to the campaign's new leads before writing. The person sees the rules on the campaign in Traxy.

Skip only by a rule the person agreed to. Never skip to get through a list faster. When a rule would skip most of the audience (say over 70%), tell the person before you skip and ask whether to loosen it.

A skip is undone only by a person: **Add back to campaign** on the lead in Traxy (the campaign's Leads tab). A lead a person added back shows `addedBack: true` in `traxy_list_campaign_leads`: the rules apply to new leads, never to it. Write its messages; never skip it again. `traxy_skip_campaign_leads` and `traxy_decide_campaign_approval` with `SKIP` refuse it (`ADDED_BACK_BY_PERSON`); the person can still skip or remove it in Traxy.

## Variables: store what you found

Store each finding with the lead as `customFields` when you write its messages (`traxy_set_lead_messages`, or `traxy_add_leads_to_campaign`): a key starts with a letter, then lowercase letters, digits and underscores, at most 40 characters. At most 20 keys, each value at most 500 characters.

```json
{"leadId": "…", "expectedRevision": 0,
 "customFields": {"original_posts_30d": "7", "followers": "4200", "latest_post_topic": "hiring SDRs"},
 "messages": ["…"]}
```

- `{{custom.<key>}}` fills from the lead's value in your messages and in the campaign's own fixed texts, now and at the send. A lead without that value is refused (`UNFILLED_PLACEHOLDER`): store it first.
- Use a variable when one text works for everyone with one detail swapped. Write the whole message when the detail changes the message.

## Branches: a different path per lead

A sequence can branch on a custom field with a `CUSTOM_FIELD_CONDITION` step: `customField: {key, operator, value}` and `branches: {yes, no}` (how many of the following steps form each way).

- Operators: `EQ`, `NE`, `GT`, `GTE`, `LT`, `LTE` (numbers compare as numbers, "1,000" is 1000), `CONTAINS`, `PRESENT`, `ABSENT` (no value).
- A lead without the field goes `no` (except with `ABSENT`).
- It is read when the lead reaches the step, so store the field before then.
- Example: creators get a short note about their content, others a question about their team.

```json
{"type": "CUSTOM_FIELD_CONDITION", "customField": {"key": "followers", "operator": "GT", "value": "1000"},
 "branches": {"yes": 1, "no": 1}, "delayMinSeconds": 0, "delayMaxSeconds": 0, "timeoutDays": null,
 "note": null, "message": null, "subject": null, "reaction": null, "chain": []}
```

followed by the Yes step, then the No step, then the steps both ways continue into. Set it with `traxy_create_campaign_draft` or `traxy_update_campaign_draft` (`sequence`, source `NEW`). The builder shows it as "If custom.followers > 1000" with its two ways.

## A/B tests

Traxy runs A/B tests natively: it assigns each lead its variant, keeps it on every step and counts the results per variant. You never assign or alternate variants yourself.

1. **Plan it.** One difference between the variants (the opener, the ask, the length), and enough leads: at least 30 contacted per variant before a winner is called. Two variants (A and B) unless the person asks for a third (C).
2. **Set it on the draft.** `traxy_update_campaign_draft` with `abTest: {"variants": [{"key": "A"}, {"key": "B"}]}`. Weights are even unless the person wants another split (`{"key": "A", "weight": 70}`, normalized to 100). It stays when you change the steps; `abTest: null` removes it.
3. **Give each variant its words.**
   - Fixed text (the same for every lead): the step's own texts are A; add the others in the step's `variants`, e.g. `{"type": "LINKEDIN_MESSAGE", "message": {"source": "FIXED_TEXT", "text": "Hi {{first_name}}, quick question about {{company}}"}, "variants": {"B": {"message": "{{first_name}}, saw what {{company}} ships. Worth a chat?"}}, ...}`. A variant can replace `note`, `message`, `subject` and `chain` (as many parts), only where the step has that text. Lint says `VARIANT_NOT_ALLOWED` or `VARIANT_UNKNOWN` when not.
   - Messages you write per lead: no texts on the step. After launch each lead shows its `variant` (`traxy_add_leads_to_campaign` results, `traxy_list_campaign_leads`): write that variant's version for it. Leave `customFields.variant` out; a different one is refused (`VARIANT_MISMATCH`).
   - Messages traxy researches and writes per lead take no variants yet.
4. **Wait.** Let the campaign run. `traxy_get_outbound_performance` with `campaignId` returns `abTest`: status, winner, and per variant its weight, leads, contacted, requests, accepted, `acceptanceRate`, replied, `replyRate`, meetings, plus each step's sends and replies per variant (`steps`).
5. **Recommend.** Compare `replyRate` (and `acceptanceRate` for connection requests). Recommend a winner only when each variant has 30+ contacted and the gap is clear; otherwise keep testing or call it a tie.
6. **Pick on the person's yes.** Picking the winner changes what every new lead gets, so give your recommendation in one or two lines and pick only when the person says yes. `traxy_pick_ab_winner` takes `campaignId` and `variant` (`A`, `B` or `C`) and answers `picked: true` with `campaignUrl`. Where a person picks it in Traxy, it changes nothing and answers `PERSON_ONLY` with `reviewUrl` (the campaign page): give that link and do not call it again. On a client that only calls listed tools, run it through `traxy_call_changing_tool` when `traxy_find_tools` marks it `destructiveHint`, otherwise through `traxy_call_tool`. After the pick, new leads get the winner and leads already in the campaign keep their variant. Add the result with its date to the playbook's `learnings` ("2026-11-18: question opener beat compliment opener, 14% vs 6% replies, 40 leads each").

The variant is also the lead's `custom.variant`: `{{custom.variant}}` prints it and a `CUSTOM_FIELD_CONDITION` on `variant` branches on it. The campaign's Analytics tab in Traxy shows the same split.
