# Identity and offer: the interview

Every message MimikFlow writes leans on two texts: who the user is
(`who_am_i`) and what they sell (`my_product`). The real results
(`social_proof_stories`) and the answers to objections (`my_objections`) feed
the reminders and the AI that answers. A website gives the offer in marketing
words; it never gives the career, the reason, the method or a client's real
figure, and those are what make a stranger answer. Thin texts give generic
messages. Invented texts give messages that lie. So: ask.

## How to run it

- Start from what exists: `get_campaign_profile`, or `prepare_onboarding_setup`
  with the site or a LinkedIn profile for a new account (drafts, saves
  nothing). Do not ask what you already have.
- Ask in small batches of two or three questions, in the user's language, in
  their words. Accept short answers; dig once ("a concrete example?"), never
  three times.
- Keep every fact the user gives, verbatim when it is a figure or a name.
  Never add a figure, a client, a result or an anecdote they did not give.
- Then write each text, show it, adjust, save on their yes. One text at a
  time: four long texts in one message get a tired "ok", not a real reading.

## The questions

### Who they are -> `who_am_i`

1. What is your role today, and since when?
2. What did you do before, that makes you credible for this? (years in the
   trade, companies, the job of their buyers they once held)
3. Why do you do this? What made you start? (a story, a frustration, a
   client who changed things)
4. How do you work, concretely, that is different? (the method, the
   steps, what you refuse to do)
5. Solo, small team, agency? Where are you based?

### What they sell -> `my_product`

6. What exactly do you sell, in one sentence a client would say?
7. For whom precisely? Who signs, who uses it?
8. What changes for the client, with a figure if possible? (time saved,
   revenue, meetings, cost)
9. How does it run: duration, format, first steps after signing?
10. Price or price range, and how it is paid? (optional: some prefer the AI
    never names a price; then write that the price is discussed on the call)
11. What do you NOT do, or not for whom? (helps the AI decline politely)

### Proofs -> `social_proof_stories`

12. Two or three clients you can talk about: who (a role and a sector is
    enough, a name only if public), the situation before, what you did, the
    result with a figure.
13. Any public proof: rating, number of clients, a known logo, a media.

### Objections -> `my_objections`

14. The three things prospects say to say no ("too expensive", "we already
    have someone", "not now", "we do it in house")... and what you answer
    that works.

MimikFlow ships default answers to common objections. When the user has no
better answer, leave the field empty: the defaults apply. Never paste the
defaults back as if they were the user's.

## Writing the texts

**`who_am_i`**, first person, 4 to 8 sentences: role, the relevant past,
the why, the method, where. Facts, no adjectives about themselves.

> I'm the founder of a firm that recruits sales engineers for industrial
> companies. Before that I spent 12 years selling automation systems, so I
> know the job I recruit for from the inside. I started because I saw good
> technicians fail as salespeople for lack of a real onboarding. We only
> present candidates we met twice and tested on a real sales case. Based in
> Lyon, team of four.

**`my_product`**, 4 to 8 sentences: what, for whom, the result, how it runs,
the price or how it is discussed, what it is not.

**`social_proof_stories`**, one story per paragraph: who, before, what was
done, the result with its figure. The reminders quote these: a story without
a figure becomes a vague claim.

**`my_objections`**, one objection per line: the objection, then the answer
the user gave, in their words.

## What never goes there

- tu/vous rules (that is `formality`), tone rules (that is `tone` and
  `communication_style`).
- Instructions to the AI ("always ask...", "never say..."): they belong to the
  step they concern, see `field-map.md`.
- The target: it lives in `my_target`. The offer says what is sold, the
  target says who buys it.
- Marketing superlatives ("leader", "unique", "revolutionary"): the AI repeats
  them to prospects, who stop reading.

## Save

`update_campaign_profile` with the approved keys only. During a new
account's setup, before LinkedIn is connected, `save_onboarding_setup`
(`approved: true`) saves the name, `who_am_i`, `my_product`, the target and
the voice; it has no place for the proofs and the objections yet, so keep
them and write them with `update_campaign_profile` right after LinkedIn is
connected.
Each value replaces the stored one: when the user approves an edit of an
existing text, write the whole new text.
