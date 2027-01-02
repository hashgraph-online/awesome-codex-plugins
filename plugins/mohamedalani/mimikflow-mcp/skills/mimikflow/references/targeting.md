# Targeting: a target that finds buyers

`my_target` is read by the prospect search and by the screening that judges
each profile. The screening sees only what a LinkedIn profile and a public
company page show. A criterion it cannot see is either ignored or, worse,
makes it reject real buyers.

## Contents

1. What a target may say
2. Broad beats narrow
3. Writing it
4. The never-contact list
5. Widening a target that runs dry
6. Reviewing a target someone else wrote
7. When the user's buyers are not on LinkedIn
8. Keep the target fresh

## 1. What a target may say

Visible: job title and seniority, function, sector, kind of company (agency,
SaaS, firm, factory), company size range, location, "hiring", posting about a
topic.

Invisible: revenue, budget, ad spend, a need ("struggles with lead gen"), an
intention ("wants to grow"), what happens inside the business ("still does
invoicing by hand"), their own clients, satisfaction with a provider.

An invisible condition may appear only on one line "Signaux bonus, aucun
n'est exigé : ..." ("Bonus signals, none required: ..."): it raises a
prospect's fit, never filters. Never write "critère bloquant", "must show",
"reject unless": `update_targeting` refuses such lines and names them.

A company size is often missing from a profile. Write it as a range ("about
10 to 200 employees"), never as a hard requirement.

## 2. Broad beats narrow

On MimikFlow's campaigns, broad targets book more meetings than hyper-niche
ones, and a niche wears out within a couple of months: acceptance holds but
replies drop. A niche works when the offer is written for that trade
(recruiting engineers for engineering firms, software for accountants), not
when a generic offer is aimed at a narrow slice.

Three layers, no more:
1. **Who**: a family of roles, not one title. "Founders, CEOs, managing
   directors and sales directors" beats "Head of Growth".
2. **Where they work**: a sector or two plus a size range.
3. **Where**: countries in the market settings; cities or regions only for a
   genuinely local business.

Then one optional bonus line.

## 3. Writing it

Too narrow (stays empty):
> B2B SaaS founders, 10-50 employees, series A in the last 18 months, using
> Hubspot, with SDRs but no outbound process, in Paris, posting weekly.

Usable:
> Founders, CEOs and sales directors of B2B SaaS and digital service
> companies, roughly 10 to 200 employees. People who sell a recurring offer
> and run prospecting themselves or with a small team.
> Bonus signals, none required: hiring salespeople, posting about client
> acquisition.

Peers instead of buyers (kills results): "LinkedIn prospecting experts,
growth agencies". That is the user's competition. Check every target for it.

The offer is not the target: "companies that need an AI agent" describes the
offer. Write who signs: "managing directors and operations directors of
SMEs, 20 to 250 employees, in services and distribution".

Hand-picked clients help: « Depuis mes clients » / "From my clients", in the
app, builds a target from 3 to 10 profiles of signed clients. Suggest it when
the user cannot describe their buyers but can name some.

Save with `update_targeting`, then preview with `search_prospects` (10 to 20
profiles, contacts nobody).

A new target also re-reads the people found and not yet contacted. It drops
only those a sentence of the new text rules out (a size, a country, a region
stated as required). Taking a role out of a list drops nobody, people the user
added stay, and a conversation is never touched. Say so before saving a
narrower target; `restore_leads` brings someone back.

## 4. The never-contact list

- Default: empty. Never propose one, never widen one.
- Write it only when the user asks for that exclusion in their own words.
- One visible kind of person or company per line: a job family, a sector, a
  named company. Never an absence ("coaches without a paid offer"), never an
  internal state: the screening cannot check it and rejects real buyers.
- Named companies, names or profile addresses (clients in progress, partners)
  go in the campaign's never-contact book (`campaign_blocklist_*`), exact and
  applied at every send. A whole CRM is excluded from the app (Paramètres >
  CRM, import).
- Effect: also re-reads the waiting prospects and drops those now excluded.
- When the wrong people are reached, sharpen `my_target`. That is the fix.

## 5. Widening a target that runs dry

Signs: `check_campaign_setup` reports a target too demanding or few new
prospects; invitations per week fall while the account has room.

In order:
1. Remove a stacked criterion (the hardest one to see on a profile).
2. Widen the role family (add the neighbouring titles who sign the same
   deal).
3. Add a neighbouring sector where the same offer sells, with the user's
   agreement.
4. Widen the place: whole countries rather than regions, a second
   French-speaking country when the offer travels.
5. Turn on the warm sources: post reactions, profile visitors, incoming
   invitations, the user's network.

`check_campaign_setup` may carry the target proposal of the week, built from
who really accepted, answered and booked. Prefer it to your own taste. It
applies in one click in the app, or you save its text with `update_targeting`.

## 6. Reviewing a target someone else wrote

`check_campaign_setup` returns the target verbatim and what the searches
observed. Quote the user's own words back when you find: stacked criteria,
two rules that cancel each other, an invisible condition outside the bonus
line, peers instead of buyers, a place outside the selected countries. When
`observed.enough_data` is false, judge the text only and never estimate the
market size. Never rewrite silently: propose the exact new text, get the yes,
then `update_targeting`.

## 7. When the user's buyers are not on LinkedIn

Consumers, local shops, trades whose owners never open LinkedIn: say it
plainly. The machine will find few people and they will not answer. Suggest
the buyer who is on LinkedIn (the franchise network, the head of purchasing,
the association), or the email channel when the market allows it.

## 8. Keep the target fresh

A campaign that writes to the same audience for weeks wears it out: people
keep accepting, fewer answer. On MimikFlow's campaigns a niche loses a good
part of its replies within two months, a broad target much less. Refreshing
the target regularly is the habit that keeps meetings coming; most users
never do it unless asked.

**When to check**: in every weekly review and every diagnosis.
`get_campaign_profile` > `target_freshness` gives `days` since the target
last changed (or since the campaign started).

**Signs it is time** (any one):
- `days` is 42 or more (six weeks);
- `days` is 28 or more and the reply rate of `get_pipeline_stats` window
  `30d` is clearly below window `lifetime`;
- `check_campaign_setup` finds the target too demanding, few new prospects,
  or carries a `weekly_target_proposal`.

**What to propose** (one, with the exact new text):
1. The week's proposal from `check_campaign_setup`: it is built from who
   really accepted, answered and booked, and applies in one click in the app.
2. Rotate to a neighbouring audience the same offer sells to: the next role
   family who signs the same deal, a sister sector, a size band above or
   below. Keep what worked (the roles who booked), change one layer.
3. Widen the place (whole countries, a second country that speaks the
   language).
4. A second campaign on the new audience while the first keeps its own, when
   the plan allows another active campaign (`subscription.campaigns`);
   with every slot taken, `offers.md`.

**How to say it**: the fact, then the move, then the text.

> Ta cible n'a pas bougé depuis 7 semaines et tes réponses sur 30 jours sont
> à 14 % contre 22 % au total : ton audience commence à s'user. Je te propose
> d'ouvrir aux directeurs des opérations des mêmes entreprises, qui signent
> le même type de mission. Nouvelle cible : « ... ». Je l'applique ?

Never rewrite a target that books meetings just because it is old: say what
you see and let the user decide. Never twice after a no. Never an exclusion
as a refresh. Saving the new text re-reads the prospects still waiting, so
say so before a narrower target.
