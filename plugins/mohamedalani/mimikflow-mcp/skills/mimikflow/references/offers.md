# Offers: the right upgrade at the right moment

A user blocked by a limit, leaving hot prospects untouched or without time to
answer, loses meetings. Proposing what unblocks them is part of helping, and
done well it is welcome. Done badly (generic, repeated, before any result) it
costs trust. Every proposal here is triggered by a fact you can read.

## Contents

1. Read the account first
2. The rules that make it work
3. Moments and what to propose (A to G)
4. How to say it
5. What each plan and option brings

## 1. Read the account first

`get_account_overview` > `subscription` (owner only):
- `plan` (`trial`, `decouverte`, `pro`, `pro_plus`, `premium` = Agence) and
  `monthly_price_eur`;
- `campaigns.active` against `campaigns.allowed` (`null` = no ceiling);
- `posts_option`: the Posts option is paid;
- in the trial: `trial_days_left` and `trial_choice` (what Pro keeps, what
  only Pro Plus keeps, what Agence adds, each with its price);
- otherwise `next_plan`: the plan above, its price, what it adds;
- `billing_page` (where a plan is changed) and `growth_page`.

`get_account_overview` > `credits` and `get_credits`: the balance, the packs
and their prices. `locked_sources` and any refusal sentence: what the plan
does not open. `list_hot_prospects`: who to act on now.

Prices come from these reads, never from memory: they change.

## 2. The rules that make it work

- **A fact first.** "Your 3 campaigns are running and you want to launch the
  HR offer" justifies Pro Plus; "Pro Plus is great" does not.
- **One proposal per moment** (end of a setup, a diagnosis, a weekly review,
  a limit hit, the trial's last days), the one that unblocks what the user is
  trying to do right now. Not a list.
- **Never twice after a no.** Note it and move on; it can come back only if
  the user raises the subject.
- **Results before money**: no plan proposal during a first setup, except
  using the trial's own features (section 3, moment A).
- **The user decides where it is decided.** A plan changes in the app
  (`billing_page`), never from the conversation. Credit packs: `buy_credits`
  returns the payment page after an explicit yes.
- **Never promise a result.** Say what it unblocks, never "you will get 10
  meetings".
- Never to a delegated member of an agency: the owner decides.
- Never when the user is upset about a problem: fix the problem first.

## 3. Moments and what to propose

### A. During the trial: make them use what they would keep

The trial runs at the Pro Plus level. Users who try the Pro Plus features
keep them. While setting up or improving a trial campaign, propose the one
that fits, as a free move inside the trial (not as a sale):
- a second offer or audience -> a second campaign (up to 3 active);
- two first-message ideas they hesitate between -> the A/B test;
- they research prospects by hand -> a custom agent does it before each
  message (`agents.md`);
- they take calls -> the note-taker reads them and prepares the follow-up.

### B. The trial's last days (`trial_days_left` <= 4)

Recap their results in figures (invitations, replies, meetings from
`get_pipeline_stats`), then match the plan to what they used:
- used only one campaign and none of the Pro Plus features -> Pro;
- used a second campaign, the A/B test, an agent, the note-taker, or the
  credits -> Pro Plus, and name what they would lose on Pro (`trial_choice`);
- several LinkedIn accounts or clients -> Agence.
Give the price and the plan page. If they hesitate on price, say what one
meeting is worth for their offer, never discount on your own.

### C. Every brief and weekly review

- Hot prospects not contacted fast, or the user wants to call them ->
  credits: `find_prospect_phone` / `contact_by_email` with `confirm=false`
  first (it says the cost), then the smallest pack that covers it if the
  balance is short.
- Credits nearly out on a paid Pro: Pro Plus brings 30 credits each month;
  say it when they buy packs every month.
- Prospects silent on LinkedIn, or the market is in France or the United
  States -> the email channel: their silent prospects also get a short email
  sequence (credits), and an email plan sends more from addresses warmed at
  their brand (taken in the app).
- Meetings booked and people not showing up -> reminders around the meeting
  on WhatsApp (a number connected in the app).
- They post on LinkedIn, or their post reactions are a strong source of
  prospects, and `posts_option` is false -> the Posts option, only when the
  Posts tools are listed; otherwise say it is set up in the app.

### D. A diagnosis

- Target runs dry or a niche wears out, every campaign slot taken -> one more
  campaign on a neighbouring audience (Pro Plus when on Pro).
- Many replies, conversations waiting days for the user (`list_escalations`),
  "I don't have time" -> the Growth offer: a consultant runs the prospecting,
  the campaigns and the posts each week, with a monthly call (`growth_page`).
- Several brands, clients or salespeople to run -> Agence: several LinkedIn
  accounts in one place, prospect pools so they never reach the same people.

### E. A refusal because of the plan

A tool refused, or `locked_sources` lists a source: say what is locked, which
plan opens it (`next_plan.adds`), its price, and the plan page. Once, plainly.

### G. A user who struggles

Signs you can read: they say it ("c'est compliqué", "je n'y arrive pas", "je
n'ai pas le temps", "ça ne marche pas"); the same settings rewritten many
times; three to four weeks running without a meeting after a diagnosis was
applied; conversations waiting days for them (`list_escalations`).

First fix what the diagnosis finds (`diagnosis.md`): an upgrade never
replaces a wrong target. Then, once, the proposal that takes the weight off:

- They lack time or do not want to run it themselves -> Growth: a
  consultant sets up and runs the prospecting, the campaigns and the posts
  each week, with a monthly call; the MimikFlow plan is included
  (`growth_page`). The strongest answer to "je galère".
- The block is a feature their plan lacks: one audience per campaign and
  every slot taken, no way to test two first messages (the A/B test), a wish
  for research or value per prospect (a custom agent, `agents.md`) -> Pro
  Plus, naming the one feature that unblocks them.
- On Découverte and writing to few people -> Pro, for the volume.

Say it as help, never as a sale: what changes for them this week. A no is
final for the conversation.

### F. A happy user

A meeting booked, "c'est top", a first client signed: mention the referral
program (the Affiliation page in the app: their contacts get a lifetime
discount). Once.

## 4. How to say it

Fact, what it unblocks, price, the next step. In the user's language, their
words, two sentences:

> Tes 3 campagnes tournent déjà et tu veux lancer ton offre RH à part. Pro
> Plus te donne 3 campagnes actives au lieu d'une (137 € par mois) : ça se
> change dans Paramètres > Facturation. Tu veux que je prépare la campagne RH
> pour qu'elle démarre dès que c'est fait ?

> Il te reste 3 jours d'essai : 41 réponses, 4 rendez-vous. Tu as utilisé le
> test A/B et ta deuxième campagne, qui restent en Pro Plus (137 € par mois),
> pas en Pro (97 €). C'est dans Paramètres > Facturation.

> Tu as 14 conversations qui t'attendent depuis plus de 3 jours. Si tu manques
> de temps pour ça, l'offre Growth existe : un consultant gère ta prospection
> et tes posts chaque semaine. Je te montre ce qu'elle contient ?

Then stop. The next move is theirs.

## 5. What each plan and option brings

| Plan or option | What it brings (facts to say) |
| --- | --- |
| Pro | the whole machine on one campaign: search, invitations, first message, reminders, the AI that answers and books in the calendar, the user's own network as a source |
| Pro Plus | Pro, plus 3 active campaigns, the first-message A/B test, connected agents, the note-taker, the targeted broadcast, 30 credits a month, the Posts option on one account |
| Agence | Pro Plus, plus several LinkedIn accounts (seats), unlimited campaigns, a calendar per campaign or account, prospect pools, webhooks |
| Growth | a consultant runs the prospecting and the posts, weekly adjustments, a monthly call; the MimikFlow plan is included |
| Credits | 1 credit = 1 prospect in the email sequence; 3 credits = 1 phone number found (nothing when none is found) |
| Email plan | addresses warmed at the user's brand that send the cold email sequences |
| WhatsApp | a number for reminders and follow-up around meetings and for prospects who answer better on their phone |
| Posts option | LinkedIn posts written in the user's voice, scheduled, their reactions feeding the prospecting |

Exact prices: `subscription`, `get_credits`, or `search_help` (the plans
article) for the options.
