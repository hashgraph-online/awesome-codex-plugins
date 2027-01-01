# Find and add people

The machine finds prospects alone, every day. This topic is for the people the
user has in mind: one person, a list, companies, a competitor's audience, a
conversation started by hand, a second campaign.

Adding is not contacting: MimikFlow reads each profile, keeps the ones that
fit, then invites and writes at a pace LinkedIn accepts. A long list lands over
several days. Say it before the user expects a hundred messages tonight.

## Contents

1. Which door
2. Search
3. One named person
4. A list of profiles
5. A list of companies
6. The audience of competitors
7. The sources that run alone
8. A conversation started by hand
9. A second campaign, or a new offer
10. Several LinkedIn accounts
11. Set aside, bring back, write now
12. Tags, news and exports

## 1. Which door

| The user says | Door |
| --- | --- |
| "find me people like..." | search (2) |
| "contact this person", with or without a way to approach them | one named person (3) |
| "here is my list": attendees, a CRM export, profile links | a list of profiles (4) |
| "here are the companies I want" | a list of companies (5) |
| "vole l'audience de mes concurrents", "people who like X's posts" | competitors (6) |
| "people who view my profile", "my network" | the sources (7) |
| "take over this conversation" | started by hand (8) |
| "I have a new offer", "another audience" | a second campaign (9) |
| "it finds nobody any more" | `diagnosis.md` section 3, then `targeting.md` |

Every addition goes to one campaign and is judged against its target. With
several campaigns, say which one and pass its `campaign_id`.

## 2. Search

`search_prospects` with a sentence a person would type: a role, a sector, a
place ("expert-comptable Bordeaux", "SaaS founder hiring salespeople Paris").
Ten people by default, twenty at most. It saves nothing and contacts nobody.
In some assistants it opens a panel where the user ticks people: then stop
there and let them choose.

- `already_in_campaign: true`: MimikFlow already has this person, skip them.
- Off target? Change the words once or twice, then look at the target itself.
  It is not a database: it shows who the machine would find.
- To add the ones they keep, section 4.

## 3. One named person

**First, the right person.** Two people share a name more often than one
thinks, and this message leaves for real. Without a link, `search_prospects`
with the name, the role and the company. Then show both in one message: the
profile you found (role, company, place, link) and the brief you would give
the machine. Add them on the user's yes, never before.

**Then** `add_prospects_to_campaign` with the profile link, `filter_mode:
"all"` (the user chose this person, so the target does not get a say) and, when
they have an idea of the approach, `cold_dm_instructions`: their brief for this
person only. Write it as they would brief a colleague: why this person, what to
open on, what to ask, what never to mention. It guides the first message and
the answers after it, so "if they already have a provider, ask what is missing"
belongs there too.

> On s'est croisés sur un salon à Lyon en octobre : son équipe cherchait un
> outil de bilan carbone. Rouvre sur cette discussion, demande où ça en est.
> Ne parle pas de prix.

Never put it in a campaign setting: every prospect would receive it.

Someone the user is already connected to and talking with is left out: that is
section 8.

## 4. A list of profiles

`add_prospects_to_campaign`, a hundred links per call. Choose the filter with
the user, in one question:

| `filter_mode` | When |
| --- | --- |
| `icp` (default) | a rough list: MimikFlow keeps only the people who match the target |
| `all` | a list they picked by hand, or people who already know them |
| `custom` + `custom_filter_instructions` | this list has its own rule ("only the ones who run a team") |

Say how many leave, to which campaign, with which filter, and wait for the
yes. Afterwards, `waiting_in_queue` says how many are still being read. The
same `cold_dm_instructions` apply to the whole list ("they attended the
webinar of the 14th").

## 5. A list of companies

`add_companies_to_campaign`: names, websites or LinkedIn company pages, a
hundred per call. MimikFlow finds the people who work there today in the
buyer's roles. About thirty companies a day per LinkedIn account.

Ask two things: how many people per company (3 by default, 10 at most) and
which roles. `titles` takes the first six, the most important first; empty
means the roles of the target. Companies on the never-contact list are left
out by themselves.

## 6. The audience of competitors

People who react to a competitor's posts care about the subject: it is one of
the warmest sources. Pro and above, trial included.

1. Ask for the subjects (or draw them from the offer) and put all the subjects,
   three at most, in ONE `find_competitor_accounts`: it can be called ten times
   a day.
2. LIST THE POSTS, not only the accounts: who wrote, what about, how many
   reactions, the link. A post tells the user in three seconds whether that
   audience is theirs. An account whose `verdict` is `poor` is not proposed;
   `good` means its people already accepted or booked.
3. The user picks. Never save an account the user has not seen.
4. `set_competitor_accounts` with that exact list, `turn_on: true`. `add` keeps
   what is there, `replace` starts over. Twenty-five accounts at most; three are
   read on each pass, the first not before an hour.

To only start or stop this source, without touching the accounts:
`switch_competitor_audience`. With no account saved, it draws its subjects from
the campaign's target and offer.

A school page is refused. The people who work at a watched company are left
out by themselves. So are those who only typed a word to receive a free
resource ("GUIDE", "Send it"): `keep_magnet_comments: true` keeps the ones
who match the target, when the user wants them.

## 7. The sources that run alone

Each one is a switch (`toggle_pipeline`); `pipelines` in
`get_account_overview` says which ones run. When your list of tools has no
switch for one of them, give the user the link of
`page_to_switch_steps_and_sources`, from the same answer, and the name of the
switch:

| Source | Who it brings | Good to know |
| --- | --- | --- |
| `engagement_scraper` | people who react to the user's posts | needs posts |
| `profile_views` | people who view their profile | |
| `invite_manager` | people who invite them | the rules to accept are in `invite_rules` |
| `first_degree_scanner` | their own network, already connected | Pro or trial |
| `competitor_audience` | section 6 | Pro or trial |
| `market` | the decision makers of the best companies of the market | France only |

Two warm sources switched on are worth more than a target rewritten twice.
`run_pipeline_now` runs one now instead of waiting: the limits of the day still
apply, so it never sends more.

## 8. A conversation started by hand

The user wrote to someone themselves and wants MimikFlow to carry on.

1. Find it: the link of the LinkedIn conversation if they have it, otherwise
   `list_manual_conversations` with the person's name (`query`). It reads the
   inbox page by page: when `has_more` is true, go on with `next_cursor`.
2. Say what will happen, then ask, one conversation at a time: with
   `handled_by: "setter"` the AI answers, reminds and works towards the goal;
   if their last message is unanswered, it answers on its next run. With
   `"me"`, MimikFlow only follows the conversation and never writes.
3. `adopt_conversation`. Nothing leaves at that moment.

## 9. A second campaign, or a new offer

| The situation | Do |
| --- | --- |
| Another audience or another offer, the first one goes on | `create_campaign` |
| The offer changed, the old one is over | `restart_campaign` |
| Same offer, the audience is worn out | the target, not a campaign: `targeting.md` section 8 |

- `create_campaign`: empty and paused. `copy_setup_from_campaign_id` copies a
  whole setup, so only the target and the offer are left to rewrite. The
  campaigns of one LinkedIn account share its weekly invitations:
  `connection_budget_pct` is this one's share, never an extra. The first
  campaign usually holds 100 %: the new one then gets 0 % and invites nobody.
  Read `connection_budget_pct` in the answer; at 0, the user splits the share
  between their campaigns in the app, in the list of campaigns (« Part des
  invitations » / "Share of invitations"), before the go. `kind` only when the
  user recruits (`candidats`, `push_cv`).
- `restart_campaign` with `confirm: false` first: it says how many prospects
  would move. The old campaign is archived with its history, the new one starts
  paused.
- Then `setup.md` from step 2, and the go.

The number of active campaigns depends on the plan
(`subscription.campaigns` in `get_account_overview`): with every slot taken,
`offers.md` moment E.

## 10. Several LinkedIn accounts

Agency plan. `list_accounts`: each account runs its own campaigns. By default
two accounts may contact the same person, which is right when they work for
two different clients. When they sell the SAME offer (the founders of one
company), `set_prospect_pool` puts them in one pool: whoever one reaches, the
others skip. It applies to the next prospects, never to the people already
there.

## 11. Set aside, bring back, write now

- `drop_leads` stops everything for these people and keeps their history. Name
  them before. Fifty per call.
- `restore_leads` brings them back where they were. The machine writes to them
  again: say so.
- `send_first_message`: one accepted connection, now, inside the day's limit.
  In validation mode it becomes a draft.

Competitors or students coming back week after week is a target to sharpen,
not people to remove one by one.

## 12. Tags, news and exports

- `tag_leads` groups people (200 per call); `list_leads` then filters on the
  tag. Useful to follow a trade show or a test.
- `set_latest_update` gives the machine a piece of news (a case, a result, an
  event, 600 characters): for 30 days, one reminder per prospect is written
  from it. The best way to wake silent people without a new campaign. App:
  « Annonce du moment » / "Latest announcement".
- `export_leads`: 300 people per call, five times a day, for a file or a
  report. The whole base is exported from the app, on the Prospects / Leads
  page.
- `find_prospect_email`: one address for the user's own files, 1 credit if
  found. It sends nothing.
