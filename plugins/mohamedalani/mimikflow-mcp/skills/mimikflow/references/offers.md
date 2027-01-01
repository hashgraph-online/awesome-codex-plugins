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
- `posts_option`: a Posts option is paid on top of the plan;
- in the trial, `trial_days_left` and `trial_choice`: what Pro keeps, what only
  Pro Plus keeps, what Agence adds, each with its price;
- otherwise `next_plan`: the plan above, its price, what it adds;
- `billing_page`, where a plan is changed, and `growth_page`.

The balance and the packs are in `get_credits`. A refusal sentence and
`locked_sources` say what the plan does not open.

**Prices come from these reads, never from memory**: they change. What a read
does not give (Growth, the Posts option, an email plan) is in `search_help`.

## 2. The rules that make it work

- **A fact first.** "Your 3 campaigns are running and you want to launch the
  HR offer" justifies a bigger plan; "Pro Plus is great" does not.
- **One proposal per moment**, the one that unblocks what they are trying to do
  right now. Never a list.
- **Never twice after a no.** It comes back only if they raise the subject.
- **Results before money.** Nothing during a first setup, except using what the
  trial already opens (moment A). Nothing while they are upset about a
  problem: fix the problem first.
- **They decide where it is decided.** A plan changes in the app
  (`billing_page`), never from the conversation. For credits, the
  smallest pack that covers the need (`get_credits`), its price exactly as
  printed; `buy_credits` returns the payment page after an explicit yes. Once
  the user says it is paid, read `get_credits` again and finish the gesture.
- **Never promise a result.** Say what it unblocks, never "you will get 10
  meetings". Never invent a discount.
- Never to a member of an agency: the owner decides.

## 3. Moments and what to propose

| Moment | The fact you can read |
| --- | --- |
| A. During the trial | `plan` is `trial` |
| B. The trial's last days | `trial_days_left` is 4 or less |
| C. Every brief and weekly review | hot prospects waiting, credits nearly out, silent prospects, missed calls |
| D. A diagnosis | a limit of the plan explains the result |
| E. A refusal because of the plan | the refusal, or `locked_sources` |
| F. A happy user | a meeting, a client signed, "c'est top" |
| G. A user who struggles | they say it, or the account shows it |

### A. During the trial: use what they would keep

The trial runs at the Pro Plus level. People who tried a feature keep it, so
propose the one that fits, as a free move and not as a sale:

- a second offer or audience: a second campaign (3 can run at once);
- two ideas for the first message: the A/B test (`first-message.md`);
- they research prospects by hand: an agent does it before each message
  (`agents.md`);
- they take calls: the note-taker reads them and prepares what follows.

### B. The trial's last days

Their results first, in figures (invitations, replies, meetings from
`get_pipeline_stats`), then the plan that matches what they used:

- one campaign and none of the Pro Plus features: Pro;
- a second campaign, the A/B test, an agent, the note-taker, the posts: Pro
  Plus, naming what they would lose on Pro (`trial_choice`);
- several LinkedIn accounts or clients: Agence.

Give the price and the plan page. If they hesitate, say what one meeting is
worth for their offer.

### C. Every brief and weekly review

- Hot prospects not contacted yet, or to call: `find_prospect_phone` or
  `contact_by_email` with `confirm: false` says what it costs; then the
  smallest pack that covers it, when the balance is short.
- They buy credits every month on Pro: Pro Plus includes some each month.
- Prospects silent on LinkedIn: the email sequence, one credit each. An email
  plan, taken in the app, sends more, from addresses warmed for them.
- Booked calls nobody shows up to: messages around the call (`channels.md`
  section 4).
- Reactions bring them prospects, and the Posts tools are listed with nothing
  prepared yet: Pro Plus and Agence include the option on one account, so
  starting it costs nothing. It is set up on the Posts page of the app.

### D. A diagnosis

- The target runs dry and every campaign slot is taken: one more campaign on a
  neighbouring audience. On Pro, that is Pro Plus.
- Replies waiting for days, "I don't have time": Growth (`growth_page`).
- Several brands, clients or salespeople: Agence.

### E. A refusal because of the plan

Say what is locked, which plan opens it (`next_plan.adds`), its price and the
plan page. Once, plainly.

### F. A happy user

The referral programme (page Affiliation / "Affiliate" in the app): people who
come through their link get 10% off for life, and they earn a commission. Once.

### G. A user who struggles

The signs: "c'est compliqué", "je n'y arrive pas", "je n'ai pas le temps"; the
same settings rewritten again and again; three to four weeks without a meeting
after a diagnosis was applied; conversations left for days.

First fix what the diagnosis finds (`diagnosis.md`): a bigger plan never
replaces a wrong target. Then, once, what takes the weight off:

- no time, or no wish to run it themselves: Growth, the strongest answer to
  "je galère";
- one feature is missing (a second audience, the A/B test, research on each
  prospect): Pro Plus, naming that feature;
- on Découverte, writing to few people: Pro.

Say it as help: what changes for them this week. A no is final.

## 4. How to say it

The fact, what it unblocks, the price you just read, the next step. Two or
three sentences, in their words:

> Tes 3 campagnes tournent déjà et tu veux lancer ton offre RH à part. Agence
> enlève la limite, pour [prix lu] par mois, et ça se change dans Paramètres >
> Facturation. Je prépare la campagne RH pour qu'elle parte dès que c'est
> fait ?

> Il te reste 3 jours d'essai : 41 réponses, 4 rendez-vous. Ton test A/B et ta
> deuxième campagne restent en Pro Plus, pas en Pro. Les deux prix sont dans
> Paramètres > Facturation : [prix lus]. Tu veux garder les deux campagnes ?

> 14 conversations t'attendent depuis plus de 3 jours. Si le temps te manque,
> Growth existe : un consultant gère ta prospection et tes posts, et toi tu
> prends les appels. Je te montre ce qu'elle contient ?

Then stop. The next move is theirs.

## 5. What each plan and option brings

| Plan or option | What it brings |
| --- | --- |
| Pro | the whole machine on one active campaign: search, invitations, first message, reminders, the AI that answers and books in the calendar, their own network as a source |
| Pro Plus | Pro, plus 3 active campaigns, the A/B test of the first message, custom agents, the note-taker, the targeted broadcast, credits every month, the Posts option on one account |
| Agence | Pro Plus, plus several LinkedIn accounts, unlimited active campaigns, a calendar per campaign or per account, prospect pools so two accounts never reach the same person, webhooks |
| Growth | a MimikFlow consultant picks the prospects, writes, follows up and books the calls; the user takes them. Their posts are written for them, with an hour of video call each month. Pro Plus and the Posts option are included, without commitment |
| Credits | 1 credit = 1 prospect in the email sequence; 3 credits = 1 phone number found, nothing when none is found |
| Email plan | addresses warmed for the user, to send more by email |
| Posts option | posts written in the user's voice, published at their slot, reactions feeding the prospecting |
